#!/bin/bash

# ============ Цвета и стили ============
RESET="\e[0m"
BOLD="\e[1m"
DIM="\e[2m"
ITALIC="\e[3m"

RED="\e[31m"
GREEN="\e[32m"
YELLOW="\e[33m"
BLUE="\e[34m"
MAGENTA="\e[35m"
CYAN="\e[36m"
WHITE="\e[37m"

BG_BLUE="\e[44m"

# ============ Хелперы ============
hr() {
    local char="${1:-─}"
    local width
    width=$(tput cols 2>/dev/null || echo 80)
    # Use bash built-in string replacement to avoid tr's byte-splitting issue
    local spaces
    printf -v spaces "%${width}s" ""
    printf "${DIM}%s${RESET}\n" "${spaces// /$char}"
}

header() {
    echo ""
    printf "${BOLD}${CYAN}  %s${RESET}\n" "$1"
    hr "═"
}

section() {
    echo ""
    printf "${BOLD}${BLUE}  %s${RESET}\n" "$1"
    hr "─"
}

# ============ Основная логика ============
OVPN_DIR="$HOME/openvpn-key"
OVPN_FILE=$(find "$OVPN_DIR" -maxdepth 1 -type f -name "*.ovpn" | head -n 1)

if [ -z "$OVPN_FILE" ]; then
    printf "${RED}❌ Не найден ни один .ovpn файл в папке: %s${RESET}\n" "$OVPN_DIR"
    exit 1
fi

ACTIVE_SESSIONS=$(openvpn3 sessions-list 2>/dev/null | grep "Path:")

if [ -n "$ACTIVE_SESSIONS" ]; then
    header "🔌 ОТКЛЮЧЕНИЕ VPN"
    
    # Извлекаем все пути сессий в массив
    mapfile -t SESSION_PATHS < <(openvpn3 sessions-list 2>/dev/null | grep "Path:" | awk '{print $2}')
    
    printf "  ${DIM}Найдено активных сессий:${RESET} ${WHITE}%d${RESET}\n" "${#SESSION_PATHS[@]}"
    hr

    failed=0
    for SESSION_PATH in "${SESSION_PATHS[@]}"; do
        printf "  ${DIM}Отключение:${RESET} ${WHITE}%s${RESET}... " "$SESSION_PATH"
        if openvpn3 session-manage --path "$SESSION_PATH" --disconnect >/dev/null 2>&1; then
            printf "${GREEN}✔ OK${RESET}\n"
        else
            printf "${YELLOW}⚠ Не удалось${RESET}\n"
            failed=$((failed + 1))
        fi
    done

    hr
    if [ $failed -eq 0 ]; then
        printf "  ${GREEN}✔ Все сессии успешно отключены.${RESET}\n"
    else
        printf "  ${YELLOW}⚠ Не удалось отключить %d сессий.${RESET}\n" "$failed"
    fi
    hr
else
    header "🚀 ПОДКЛЮЧЕНИЕ VPN"
    printf "  ${DIM}Конфигурация:${RESET} ${WHITE}%s${RESET}\n" "$OVPN_FILE"
    hr

    LOG_FILE="/tmp/openvpn3-connect-$$.log"
    SESSION_OUT="/tmp/openvpn3-session-out-$$.txt"

    openvpn3 log --config "$OVPN_FILE" --log-level 6 > "$LOG_FILE" 2>&1 &
    LOG_PID=$!

    sleep 0.5

    openvpn3 session-start --config "$OVPN_FILE" > "$SESSION_OUT" 2>&1 &
    VPN_PID=$!

    cleanup() {
        printf "\e[?25h"
        kill "$LOG_PID" 2>/dev/null
        wait "$LOG_PID" 2>/dev/null
        rm -f "$LOG_FILE" "$SESSION_OUT"
    }
    trap cleanup EXIT INT TERM

    printf "\e[?25l"

    SECONDS=0
    spinstr='⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'
    i=0
    stage="Инициализация"
    stage_color="$DIM"
    last_count=0

    detect_stage() {
        if   grep -q "Client connected"                      "$LOG_FILE" 2>/dev/null; then echo "Соединение установлено|$GREEN"
        elif grep -q "Client INFO: Connected:"               "$LOG_FILE" 2>/dev/null; then echo "Настройка туннеля|$GREEN"
        elif grep -qE "Client INFO: Connecting[[:space:]]*$" "$LOG_FILE" 2>/dev/null; then echo "Повторное подключение|$YELLOW"
        elif grep -q "Waiting for server response"           "$LOG_FILE" 2>/dev/null; then echo "Ожидание ответа сервера|$YELLOW"
        elif grep -q "Client connecting"                     "$LOG_FILE" 2>/dev/null; then echo "Установка соединения|$CYAN"
        elif grep -q "Starting connection"                   "$LOG_FILE" 2>/dev/null; then echo "Запуск соединения|$CYAN"
        elif grep -q "Configuration OK"                      "$LOG_FILE" 2>/dev/null; then echo "Конфигурация загружена|$BLUE"
        else echo "Инициализация|$DIM"
        fi
    }

    # Отрисовка одной строки лога с цветом по уровню
    render_log_line() {
        local line="$1"
        local ts_rest
        ts_rest=$(echo "$line" | sed -E 's/^([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2})(.*)$/\1|\2/')

        local ts="${ts_rest%%|*}"
        local rest="${ts_rest#*|}"

        local color="$WHITE"
        local tag=""

        if echo "$rest" | grep -q "\[STATUS\]"; then
            tag="STATUS"
            color="$CYAN"
        elif echo "$rest" | grep -q "Client INFO:"; then
            tag="INFO"
            color="$BLUE"
        elif echo "$rest" | grep -q "Client WARN:"; then
            tag="WARN"
            color="$YELLOW"
        elif echo "$rest" | grep -q "Client ERROR:"; then
            tag="ERROR"
            color="$RED"
        elif echo "$rest" | grep -q "Client FATAL:"; then
            tag="FATAL"
            color="$RED"
        elif echo "$rest" | grep -q "Client VERB1:"; then
            tag="VERB1"
            color="$DIM"
        fi

        printf "  ${DIM}%s${RESET}  ${color}${BOLD}[%-6s]${RESET} ${color}%s${RESET}\n" \
            "$ts" "$tag" "$(echo "$rest" | sed -E 's/.*(Client (INFO|WARN|ERROR|FATAL|VERB1):|\[STATUS\] Connection,)\s*//')"
    }

    while kill -0 "$VPN_PID" 2>/dev/null; do
        IFS='|' read -r stage stage_color <<< "$(detect_stage)"

        # Вывод новых строк лога над строкой статуса
        current_count=$(wc -l < "$LOG_FILE" 2>/dev/null || echo 0)
        if [ "$current_count" -gt "$last_count" ]; then
            printf "\r\e[K"
            while IFS= read -r line; do
                render_log_line "$line"
            done < <(sed -n "$((last_count+1)),${current_count}p" "$LOG_FILE" 2>/dev/null \
                     | grep -E "\[STATUS\]|Client (INFO|WARN|ERROR|FATAL|VERB1)")
            last_count=$current_count
        fi

        # Строка статуса
        frame=${spinstr:$((i % ${#spinstr})):1}
        elapsed=$((SECONDS))
        mm=$((elapsed/60))
        ss=$((elapsed%60))

        # Меняем цвет таймера, если стало долго
        if [ $elapsed -ge 120 ]; then
            time_color="$RED"
            warn=" ${RED}${BOLD}(долго!)${RESET}"
        elif [ $elapsed -ge 60 ]; then
            time_color="$YELLOW"
            warn=""
        else
            time_color="$DIM"
            warn=""
        fi

        printf "\r  ${stage_color}${BOLD}%s${RESET}  ${stage_color}%s...${RESET} ${time_color}[%02d:%02d]${RESET}%b  " \
            "$frame" "$stage" "$mm" "$ss" "$warn"
        i=$((i+1))
        sleep 0.1
    done

    wait "$VPN_PID"
    VPN_EXIT_CODE=$?

    # Догоняем оставшиеся строки лога
    current_count=$(wc -l < "$LOG_FILE" 2>/dev/null || echo 0)
    if [ "$current_count" -gt "$last_count" ]; then
        printf "\r\e[K"
        while IFS= read -r line; do
            render_log_line "$line"
        done < <(sed -n "$((last_count+1)),${current_count}p" "$LOG_FILE" 2>/dev/null \
                 | grep -E "\[STATUS\]|Client (INFO|WARN|ERROR|FATAL|VERB1)")
    fi

    printf "\r\e[K"
    printf "\e[?25h"
    trap - EXIT INT TERM

    kill "$LOG_PID" 2>/dev/null
    wait "$LOG_PID" 2>/dev/null

    if [ $VPN_EXIT_CODE -eq 0 ]; then
        echo ""
        printf "${GREEN}${BOLD}  ✔ VPN подключён.${RESET}\n"

        NEW_SESSION_PATH=$(openvpn3 sessions-list | grep "Path:" | tail -n 1 | awk '{print $2}')
                if [ -n "$NEW_SESSION_PATH" ]; then
            section "📊 СТАТИСТИКА СЕССИИ"
            
            # Легенда для понимания уровней
            # printf "  ${DIM}Сеть — реальный трафик вашего интерфейса (Wi-Fi/Ethernet).${RESET}\n"
            # printf "  ${DIM}Туннель — полезные данные, прошедшие шифрование.${RESET}\n\n"

            openvpn3 session-stats --path "$NEW_SESSION_PATH" | while IFS= read -r line; do
                if [[ "$line" =~ ^([[:space:]]+[A-Z_]+\.+)(.*)$ ]]; then
                    padded_key="${BASH_REMATCH[1]}"
                    val="${BASH_REMATCH[2]}"
                    
                    # Извлекаем чистое имя ключа (убираем пробелы и точки)
                    key="${padded_key//[^A-Z_]/}"
                    
                    desc=""
                    case "$key" in
                        BYTES_IN)          desc="входящий трафик (сеть)" ;;
                        BYTES_OUT)         desc="исходящий трафик (сеть)" ;;
                        PACKETS_IN)        desc="входящие пакеты (сеть)" ;;
                        PACKETS_OUT)       desc="исходящие пакеты (сеть)" ;;
                        TUN_BYTES_IN)      desc="входящий трафик (туннель)" ;;
                        TUN_BYTES_OUT)     desc="исходящий трафик (туннель)" ;;
                        TUN_PACKETS_IN)    desc="входящие пакеты (туннель)" ;;
                        TUN_PACKETS_OUT)   desc="исходящие пакеты (туннель)" ;;
                        TCP_CONNECT_ERROR) desc="ошибки TCP-подключения" ;;
                        N_RECONNECT)       desc="кол-во переподключений" ;;
                    esac
                    
                    if [ -n "$desc" ]; then
                        printf "  %s${CYAN}${BOLD}%s${RESET}  ${DIM}%s${RESET}\n" "$padded_key" "$val" "$desc"
                    else
                        printf "  %s${CYAN}${BOLD}%s${RESET}\n" "$padded_key" "$val"
                    fi
                else
                    printf "%s\n" "$line"
                fi
            done
        fi
    else
        echo ""
        printf "${RED}${BOLD}  ✘ Ошибка при подключении VPN.${RESET}\n"
        section "📜 ПОЛНЫЙ ЛОГ"
        cat "$LOG_FILE"
        rm -f "$LOG_FILE" "$SESSION_OUT"
        exit 1
    fi

    rm -f "$LOG_FILE" "$SESSION_OUT"
    hr "═"
fi

echo ""
printf "${DIM}Нажмите любую клавишу для продолжения...${RESET}"
read -n 1 -s
printf "\r\e[K"