# 🔐 OpenVPN3 Manager

<p align="center">
  <img src="images/logo.png" width="100" alt="Логотип OpenVPN3 Manager">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.8%2B-blue">
  <img alt="PyQt5" src="https://img.shields.io/badge/PyQt5-5.15-green">
  <img alt="Platform" src="https://img.shields.io/badge/platform-Linux-lightgrey">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-blue">
</p>

<p align="center">
  Простой графический менеджер для <a href="https://openvpn.net/cloud-docs/tutorials/configuration-guide/tutorials/linux.html">OpenVPN 3</a> на Linux.<br>
  Управляйте профилями, подключайтесь в один клик и наблюдайте за статистикой трафика в реальном времени.
</p>

---

## ✨ Возможности

- 🖥️ **Удобный GUI** на PyQt5 с тёмной темой
- 📁 **Импорт `.ovpn` профилей** — хранятся локально, в `~/.config/openvpn3-manager/ovpn_files/`
- 🚀 **Подключение одним кликом** через `openvpn3 session-start`
- 📊 **Статистика сессии в реальном времени** — входящий/исходящий трафик, пакеты, туннельные данные, переподключения
- 📜 **Живой лог** с цветовой подсветкой (STATUS / ERROR / INFO)
- 🗂️ **Системный трей** — сворачивайте окно, VPN продолжит работать
- 🔌 **Автоотключение при выходе** — при закрытии окна все активные сессии корректно завершаются
- 🔒 **Локальное хранение** — профили и конфиг не покидают ваш компьютер

---

## 📸 Скриншоты

<p align="center">
  <img src="images/screenshot-main.png" width="800" alt="Главный экран">
  <br><i>Главное окно с логом подключения</i>
</p>

<p align="center">
  <img src="images/screenshot-stats.png" width="800" alt="Статистика сессии">
  <br><i>Статистика трафика после подключения</i>
</p>

<p align="center">
  <img src="images/screenshot-tray.png" width="15" alt="Трей">
  <br><i>Иконка в системном трее (зелёная — подключено)</i>
</p>

---

## 📋 Требования

| Компонент | Версия | Зачем |
|-----------|--------|-------|
| **Linux** | любая современная | использует CLI `openvpn3`, `~/.config`, системный трей |
| **Python** | 3.8+ | язык приложения |
| **PyQt5** | 5.15+ | графический интерфейс |
| **OpenVPN 3** | актуальная | ядро — установщик `openvpn3` из репозитория OpenVPN |

> ⚠️ **Windows и macOS не поддерживаются** — приложение завязано на Linux-пакет `openvpn3` и путь `~/.config`.

---

## 📦 Установка

### 1. Установите OpenVPN 3

**Ubuntu / Debian:**

```bash
sudo apt install apt-transport-https
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://packages.openvpn.net/packages-repo.gpg | sudo tee /etc/apt/keyrings/openvpn.asc > /dev/null
echo "deb [signed-by=/etc/apt/keyrings/openvpn.asc] https://packages.openvpn.net/openvpn3/debian $(lsb_release -cs) main" | \
  sudo tee /etc/apt/sources.list.d/openvpn3.list
sudo apt update
sudo apt install openvpn3
```

**Fedora / RHEL:**

```bash
sudo dnf config-manager --add-repo https://packages.openvpn.net/openvpn3/rpm/openvpn3.repo
sudo dnf install openvpn3
```

Проверьте установку:

```bash
openvpn3 version
```

### 2. Установите PyQt5

**Системный пакет (рекомендуется):**

```bash
# Debian / Ubuntu
sudo apt install python3-pyqt5

# Fedora
sudo dnf install python3-qt5
```

**Или через pip:**

```bash
pip install PyQt5
```

### 3. Склонируйте репозиторий

```bash
git clone git@github.com:climbmunchkin/openvpn3-manager.git
cd openvpn3-manager
```

### 4. Запустите

```bash
python3 openvpn3_manager.py
```

Или сделайте исполняемым и запускайте напрямую:

```bash
chmod +x openvpn3_manager.py
./openvpn3_manager.py
```

---

## 🚀 Использование

### Добавление профиля

1. Нажмите **`+`** рядом с выпадающим списком
2. Выберите `.ovpn` файл в диалоге
3. Файл **скопируется** в `~/.config/openvpn3-manager/ovpn_files/`
4. Профиль появится в списке

> 💡 Дубликаты обрабатываются автоматически: `vpn.ovpn` → `vpn_1.ovpn`, `vpn_2.ovpn` и т.д.

### Подключение

1. Выберите профиль в списке
2. Нажмите **«Подключить VPN»**
3. Прогресс-бар покажет процесс
4. В логе появятся строки подключения и, после успеха, **статистика сессии**

### Отключение

- Нажмите **«Отключить VPN»** (кнопка меняется после подключения)
- Или выберите **«Выход (отключить VPN)»** в трее
- Или просто закройте окно — приложение само отключит все сессии

### Сворачивание в трей

- Кликните на иконку в трее — откроется окно
- Сверните окно (иконка `—`) — оно уйдёт в трей, VPN продолжит работу
- Правый клик по иконке → **«Подключить»** / **«Отключить»** / **«Выход»**
- Иконка **зелёная** — VPN подключён, **серая** — отключён

### Удаление профиля

1. Выберите профиль
2. Нажмите **`−`**
3. Подтвердите удаление
4. Файл удалится и из хранилища, и из списка

---

## 📊 Что показывает статистика

После подключения приложение запрашивает `openvpn3 session-stats` и выводит:

| Поле | Описание |
|------|----------|
| `BYTES_IN` / `BYTES_OUT` | Трафик на сетевом уровне (реальные байты «в эфире») |
| `PACKETS_IN` / `PACKETS_OUT` | Сетевые пакеты |
| `TUN_BYTES_IN` / `TUN_BYTES_OUT` | Трафик в туннеле (уже расшифрованные данные) |
| `TUN_PACKETS_IN` / `TUN_PACKETS_OUT` | Пакеты в туннеле |
| `TCP_CONNECT_ERROR` | Ошибки TCP-подключения |
| `N_RECONNECT` | Количество переподключений |

> 💡 Разница между **сетью** и **туннелем** — это накладные расходы шифрования и заголовков.

---

## 🗂️ Где хранятся данные

```
~/.config/openvpn3-manager/
├── configs.json          # список профилей (имя + путь)
└── ovpn_files/
    ├── my-vpn.ovpn       # копии ваших конфигов
    └── another.ovpn
```

> 🔒 Все данные локальны, ничего не отправляется по сети.

---

## 🏗️ Как это работает

```
┌──────────────────┐         ┌─────────────────────┐
│   PyQt5 GUI      │  QProcess│  openvpn3 CLI       │
│  (openvpn3_      │─────────▶│  session-start      │
│   manager.py)    │         │  session-manage     │
│                  │◀─────────│  sessions-list      │
│                  │ stdout   │  session-stats      │
│                  │         │  log                │
└──────────────────┘         └─────────────────────┘
        │
        ▼
~/.config/openvpn3-manager/
  configs.json + ovpn_files/
```

Приложение **не реализует VPN-протокол само** — оно управляет официальной утилитой `openvpn3` через `QProcess`, парсит её вывод и показывает в GUI.

---

## 🛠️ Устранение неполадок

### `openvpn3: command not found`

OpenVPN 3 не установлен. См. раздел «Установка».

### `Failed to start session` / подключение падает

Проверьте вручную:

```bash
openvpn3 session-start --config ~/.config/openvpn3-manager/ovpn_files/your.ovpn
```

Если команда выдаёт ошибку — проблема в самом OpenVPN3 или в `.ovpn` файле (неверные сертификаты, хост, порт).

### Приложение не запускается: `ModuleNotFoundError: No module named 'PyQt5'`

Установите PyQt5 (см. выше). Если ставили через `pip`, убедитесь, что запускаете тем же Python:

```bash
python3 -c "import PyQt5; print(PyQt5.__file__)"
```

### Иконка не появляется в трее

Проверьте, что у вас есть системный трей (в GNOME расширение **AppIndicator**). Если трея нет, приложение всё равно работает — просто без сворачивания.

### VPN не отключается при выходе

Приложение вызывает `openvpn3 session-manage --path ... --disconnect` для каждой сессии. Если что-то пошло не так, можно отключить вручную:

```bash
openvpn3 sessions-list
openvpn3 session-manage --path /net/openvpn/v3/sessions/... --disconnect
```

### Логи «не идут» при подключении

`openvpn3 log --log-level 6` пишет в **stderr**, а Qt может его не подхватить в некоторых окружениях. Откройте отдельный терминал и запустите:

```bash
openvpn3 log --config your.ovpn --log-level 6
```

---

## 🧩 Ограничения

- ❌ **Только Linux** — из-за `openvpn3` и `~/.config`
- ❌ **Один VPN за раз** — приложение управляет «первой активной сессией»; параллельные профили не поддерживаются
- ❌ **Нет автозапуска** — приложение не стартует при загрузке системы (можно добавить `.desktop`-файл вручную)
- ❌ **Нет хранения паролей** — если `.ovpn` требует логин/пароль, `openvpn3` запросит их в терминале; сейчас приложение не передаёт их из GUI
- ⚠️ **Сворачивание вместо закрытия** — по задумке, но если хотите именно закрывать, используйте `«Выход (отключить VPN)»` в трее

---

## 🗺️ Roadmap (идеи на будущее)

- [ ] Поддержка ввода логина/пароля прямо в GUI (через `--auth` / config-файл)
- [ ] Автоподключение при старте системы
- [ ] Индикатор текущей скорости (байт/сек) рядом с иконкой трея
- [ ] Несколько профилей одновременно (несколько сессий)
- [ ] Экспорт/импорт списка профилей
- [ ] Горячие клавиши (Ctrl+C — подключить, Ctrl+D — отключить)

---

## 🧑‍💻 Для разработчиков

### Структура проекта

```
openvpn3-manager/
├── openvpn3_manager.py     # весь код (один файл)
├── README.md
├── LICENSE
└── images/                 # скриншоты для README
```

### Основные классы и методы

| Метод | Что делает |
|-------|-----------|
| `load_configs()` / `save_configs()` | Работа с `configs.json` |
| `import_ovpn_file()` | Копирует `.ovpn`, обрабатывает дубликаты |
| `remove_ovpn()` | Удаляет профиль и файл |
| `refresh_combo()` | Обновляет выпадающий список |
| `init_tray()` | Создаёт иконку и меню трея |
| `connect_vpn()` | Запускает `session-start` + `log` |
| `read_log_output()` | Парсит stderr/stderr от `openvpn3 log` |
| `on_connect_finished()` | Обрабатывает завершение `session-start` |
| `log_stats()` | Запрашивает и парсит `session-stats` |
| `disconnect_vpn()` | Отключает **все** активные сессии |
| `disconnect_all_sessions()` | Синхронное отключение при выходе |
| `create_tray_icon()` | Рисует иконку программно (зелёная/серая) |

### Отладка

```bash
# Подробный вывод Qt
QT_LOGGING_RULES="*.debug=true" python3 openvpn3_manager.py

# Проверка команд вручную
openvpn3 sessions-list
openvpn3 session-stats --path /net/openvpn/v3/sessions/...
```

---

## 🤝 Contributing

Pull requests приветствуются! Особенно полезны:

- 🐛 **Багрепорты** с логами из `openvpn3 log`
- 🌍 **Переводы** интерфейса (сейчас только русский)
- ✨ **Фичи** из Roadmap

Перед PR:

```bash
# Форкните репозиторий, затем:
git clone git@github.com:ваш-логин/openvpn3-manager.git
cd openvpn3-manager
git checkout -b feature/my-improvement
# ... правки ...
git push -u origin feature/my-improvement
```

Затем откройте PR против `main` оригинального репозитория.

---

## 📄 Лицензия

MIT License — см. [LICENSE](LICENSE).

---

## 🙏 Благодарности

- [OpenVPN 3](https://openvpn.net/cloud-docs/) — за CLI, который делает всю тяжёлую работу
- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) — за удобный GUI-фреймворк
- Всем, кто тестирует и присылает фидбек ❤️

---

<p align="center">
  <b>Если проект оказался полезен — поставьте ⭐ на GitHub!</b>
</p>