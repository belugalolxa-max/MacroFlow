LANG = "en"
RU = dict(x.split("=", 1) for x in """Run=Запуск|Stop=Стоп|New Macro=Новый макрос|Search macros...=Поиск макросов...|Status=Статус|Idle=Ожидание|Running=Выполняется|Error=Ошибка|Add a trigger node=Добавьте ноду-триггер
All=Все|Triggers=Триггеры|Mouse=Мышь|Keyboard=Клавиатура|Logic=Логика|Vision=Зрение|System=Система
Node Settings=Настройки ноды|Duplicate=Дублировать|Delete=Удалить|Rename=Переименовать|Pick=Указать|Select=Выделить|Full screen=Весь экран|Capture=Снять|File…=Файл…
Settings=Настройки|General=Общие|Hotkeys=Горячие клавиши|Performance=Производительность|Import & Export=Импорт и экспорт|Language=Язык|Start with Windows=Запуск с Windows|Show grid=Показывать сетку|Grid size=Шаг сетки|Panic key=Клавиша остановки|Tick delay, ms=Задержка тика, мс|Export macro=Экспорт макроса|Import macro=Импорт макроса|Not a macro file=Это не файл макроса|This macro runs commands. Import?=Макрос выполняет команды. Импортировать?
Hotkey Trigger=Горячая клавиша|Pixel Trigger=Триггер пикселя|Image Trigger=Триггер картинки|Timer Trigger=Таймер|Window Trigger=Триггер окна|Color Area Trigger=Изменение области
Mouse Click=Клик мыши|Mouse Hold=Зажать мышь|Mouse Release=Отпустить мышь|Mouse Move=Движение мыши|Relative Move=Сдвиг мыши|Mouse Drag=Перетаскивание|Mouse Scroll=Прокрутка|Circle / Jitter=Круг / дрожание|Double Click=Двойной клик
Key Press=Нажать клавишу|Key Hold=Зажать клавишу|Key Release=Отпустить клавишу|Type Text=Ввод текста|Clipboard=Буфер обмена|Key Combo=Комбинация клавиш|Hold Key Until=Держать до события
Delay=Пауза|Loop=Цикл|While=Пока|Variable=Переменная|Condition=Условие|Random Branch=Случайный выбор|Sub-Macro=Подмакрос|Break / Continue=Прервать / дальше|Math Operation=Математика|Comment=Заметка
Image Search=Поиск картинки|Pixel Color Check=Проверка цвета|Wait For=Ждать появления|OCR Search=Поиск текста|Wait Until Gone=Ждать исчезновения
Window Focus=Фокус окна|Launch App=Запустить|Play Sound=Звук|Notification=Уведомление|Stop Macro=Стоп макроса|Close / Kill=Закрыть процесс|Set Clipboard=Записать в буфер|Paste Clipboard=Вставить из буфера
Hotkey=Клавиша|Mode=Режим|Button=Кнопка|Action=Действие|Hold, ms=Удержание, мс|Target=Цель|Point=Точка|Random ±px=Разброс ±px|Motion=Движение|Move time, ms=Время движения, мс|Window title contains=Заголовок окна|Color=Цвет|Tolerance=Допуск|Image=Картинка|Confidence %=Совпадение %|Search area=Область|Click count=Число кликов|To X=До X|To Y=До Y|End point=Конечная точка|Drag time, ms=Время переноса, мс|Direction=Направление|Ticks=Щелчки
Key (ctrl+c)=Клавиша (ctrl+c)|Hold from, ms=Держать от, мс|Hold to, ms=Держать до, мс|Text=Текст|Char delay from, ms=Между буквами от|Char delay to, ms=Между буквами до|Delay from, ms=Пауза от, мс|Delay to, ms=Пауза до, мс|If=Если|Chance A, %=Шанс A, %|Chance B, %=Шанс B, %|Chance C, %=Шанс C, %|Auto-click center=Автоклик в центр|Watch=Следить за|Every=Каждые|Unit=Единица|dX, px=dX, px|Key=Клавиша|Repeat while=Повторять пока|Name=Имя|Operation=Операция|Value=Значение|Macro=Макрос|Timeout, s=Таймаут, с|Find text=Искать текст|Path or command=Путь или команда|Message=Сообщение|Frequency, Hz=Частота, Гц|Length, ms=Длина, мс|Changed, %=Изменилось, %|Radius, px=Радиус, px|Duration, ms=Длительность, мс|Interval, ms=Интервал, мс|Combo=Комбинация|Window or process.exe=Окно или process.exe
Press=Нажатие|Toggle=Вкл/выкл|Hold=Удержание|Left=Левая|Right=Правая|Middle=Средняя|Single=Одиночный|Double=Двойной|Coords=Координаты|Found image=Найденная цель|Instant=Мгновенно|Human=Плавно|Up=Вверх|Down=Вниз|Key Down=Зажать|Key Up=Отпустить|Copy text=Копировать|Paste=Вставить|Read to variable=В переменную|Present=Есть|Absent=Нет|Pixel=Пиксель|Seconds=Секунды|Minutes=Минуты|Set=Задать|Add=Прибавить|Subtract=Вычесть|Multiply=Умножить|Yes=Да|No=Нет|Circle=Круг|Jitter=Дрожание|Break=Прервать|Continue=Продолжить|Close window=Закрыть окно|Kill process=Завершить процесс
True=Да|False=Нет|Found=Найдено|Not Found=Не найдено|Match=Совпало|No Match=Не совпало|Timeout=Таймаут|Gone=Исчезло|Body=Тело|Completed=Готово
Minimize=Свернуть|Full screen (F11)=Полный экран (F11)|Close=Закрыть""".replace("\n", "|").split("|"))
RU["Repeats (0 = ∞)"] = "Повторы (0 = ∞)"
RU.update({"Cancel": "Отмена", "Name is empty or already used": "Имя пустое или занято", "Delete this macro?": "Удалить этот макрос?", "Search nodes...": "Поиск нод...", "Fonts": "Шрифты"})

def set_language(code):
    """Единственное место смены языка. Возвращает реально установленный код."""
    global LANG
    LANG = code if code in ("en", "ru") else "en"
    return LANG

def T(s):
    return RU.get(s, s) if LANG == "ru" else s
RU.update({"Count < N": "Счётчик < N", "Count >= N": "Счётчик >= N", "Every N-th": "Каждый N-й", "Last search found": "Последний поиск успешен",
    "Var > N": "Переменная > N", "Var < N": "Переменная < N", "Var = N": "Переменная = N", "dY, px": "dY, px", "REC": "ЗАП",
    "Unknown hotkey": "Неизвестная клавиша", "Failed to load from": "Не удалось загрузить из", "Could not save settings": "Не удалось сохранить настройки"})
RU.update({"Home": "Домой", "Desktop": "Рабочий стол", "Documents": "Документы", "Downloads": "Загрузки", "File name": "Имя файла", "Save": "Сохранить", "Open": "Открыть", "Image": "Картинка",
    "Cannot open this folder": "Не удалось открыть папку", "File exists. Press Save again to replace it.": "Файл уже есть. Нажмите «Сохранить» ещё раз, чтобы заменить.", "File not found": "Файл не найден", "Could not save the file": "Не удалось сохранить файл"})
RU.update({'Process Trigger': 'Триггер процесса', 'Idle Trigger': 'Триггер простоя', 'Mouse Pattern': 'Поиск по спирали', 'Click Color': 'Клик по цвету', 'Key Spam': 'Серия нажатий', 'Wait For Key': 'Ждать клавишу', 'Switch': 'Переключатель', 'Cooldown': 'Кулдаун', 'Count Images': 'Счёт картинок', 'Screenshot': 'Скриншот', 'Media Control': 'Звук и медиа', 'HTTP Request': 'HTTP-запрос', 'Process .exe': 'Процесс .exe', 'Fire when it': 'Когда он', 'Starts': 'Запустился', 'Exits': 'Закрылся', 'Idle, s': 'Простой, с', 'Pattern': 'Узор', 'Spiral': 'Спираль', 'Grid': 'Сетка', 'Radius, px': 'Радиус, px', 'Step, px': 'Шаг, px', 'Pause per point, ms': 'Пауза в точке, мс', 'From screen': 'С экрана', 'Presses per second': 'Нажатий в секунду', 'Duration, ms': 'Длительность, мс', 'Timeout, s (0 = ∞)': 'Таймаут, с (0 = ∞)', 'Choose by': 'Выбор по', 'Counter': 'Счётчику', 'Random': 'Случайно', 'Once per, s': 'Раз в, с', 'Save to variable': 'В переменную', 'At least N': 'Не меньше N', 'Play / Pause': 'Плей / пауза', 'Next Track': 'Следующий трек', 'Previous Track': 'Прошлый трек', 'Volume Up': 'Громче', 'Volume Down': 'Тише', 'Mute': 'Без звука', 'Repeat': 'Повторов', 'Method': 'Метод', 'POST body': 'Тело POST', 'Pressed': 'Нажата', 'Pass': 'Пропуск', 'Blocked': 'Ждём', 'Failed': 'Ошибка', 'Found': 'Найдено', 'Not Found': 'Не найдено', 'Timeout': 'Таймаут', 'This macro runs commands or sends web requests. Import?': 'Макрос выполняет команды или отправляет веб-запросы. Импортировать?'})
RU.update({"Rename macro": "Переименовать макрос", "Delete macro": "Удалить макрос", "Delete macro '{}'?": "Удалить макрос '{}'?", "Save": "Сохранить"})
RU.update({"LMB": "ЛКМ", "RMB": "ПКМ", "MMB": "СКМ", "Start": "начало", "End": "конец", "this node": "эта нода",
    "Click to choose · Esc or right click to cancel": "ЛКМ: выбрать точку · Esc или ПКМ: отмена",
    "Drag to select an area · Esc or right click to cancel": "Выделите область мышью · Esc или ПКМ: отмена"})
RU.update({"Right click a dot to delete it": "ПКМ по кружку: удалить", "Point not set": "Точка не задана"})

RU.update({"Loop Thread": "Нить цикла", "Mode": "Режим", "Infinite (∞)": "Бесконечно (∞)", "Count (N)": "Число (N)", "Until Stop": "До остановки", "Repeats": "Повторов", "Loop Delay (ms)": "Задержка цикла (мс)", "Delete Loop": "Удалить цикл", "Chain": "Цепочка", "Chain & Loop": "Цепочка и цикл"})
RU.update({"Press any key...": "Нажмите клавишу...", "Not set": "Не задано"})
RU.update({"Delete Link": "Удалить связь"})
RU.update({"Save Recorded Macro": "Сохранить записанный макрос", "Discard": "Не сохранять"})
RU.update({"({})": "({} шт.)", "Previous type": "Предыдущий тип", "Next type": "Следующий тип", "Selected type": "Тип нод", "Values differ": "Значения различаются"})
RU.update({"Record": "Запись", "Events": "Событий", "Record key": "Клавиша записи", "Auto-loop recorded chain": "Зациклить записанную цепочку"})
RU.update({"Highlight Execution": "Подсветка выполнения", "Target Window": "Целевое окно", "All Screen (Global)": "Весь экран (глобально)",
    "Pick Window": "Выбрать окно", "Refresh list": "Обновить список", "Paused": "Пауза", "Window is closed or minimized": "Окно закрыто или свёрнуто"})
RU.update({"Choose Template": "Выберите шаблон", "Create": "Создать", "Macro name": "Имя макроса",
    "Empty Canvas": "Пустой холст", "Smart Auto-Clicker": "Умный автокликер", "Vision Image Bot": "Бот с поиском картинки", "Conditional Loop": "Цикл с проверкой цвета",
    "A blank sheet to build from scratch.": "Чистый лист для сборки с нуля.", "{key} → click ±5 px → 80–150 ms ↻": "{key} → клик ±5 px → 80–150 мс ↻",
    "{key} → find image → click or wait ↻": "{key} → поиск → клик или пауза ↻", "{key} → color → key → counter ↻": "{key} → цвет → клавиша → счётчик ↻"})
RU.update({"Gaming": "Игры",
    "Utility": "Утилиты",
    "Rapid Fire (Key Spam)": "Быстрый спам клавиши",
    "Hold {key} → E at 15 CPS ↻": "Держите {key} → E, 15 раз/с ↻",
    "Bezier Smart Clicker": "Умный кликер с кривой Безье",
    "{key} → curved move → click ±6 px ↻": "{key} → по кривой → клик ±6 px ↻",
    "Auto-Loot Spiral Search": "Авто-лут по спирали",
    "{key} → spiral → click by color ↻": "{key} → спираль → клик по цвету ↻",
    "OCR Text Watcher": "OCR-триггер по тексту",
    "{key} → find text → click and beep ↻": "{key} → поиск текста → клик и звук ↻",
    "Anti-AFK Movement": "Анти-АФК движение",
    "{key} → random W A S D → wait 15–30 s ↻": "{key} → случайно W A S D → пауза 15–30 с ↻",
    "Auto Potion by Pixel": "Авто-зелье по цвету пикселя",
    "Run → low bar color → key 1, every 3 s": "Запуск → полоска пуста → клавиша 1 раз в 3 с",
    "Screen Monitor + Webhook": "Монитор экрана с уведомлением",
    "{key} → wait image → screenshot → alert": "{key} → ждать картинку → скриншот → сигнал",
    "Window Auto-Focus Macro": "Авто-фокус окна и запуск",
    "Run → window appears → click → type": "Запуск → появилось окно → клик → ввод",
    "3-Point Farm Route": "Фарм по 3 точкам",
    "{key} → point 1 → 2 → 3 ↻": "{key} → точка 1 → 2 → 3 ↻",
    "Inventory Drag Sorter": "Авто-перетаскивание предметов",
    "{key} → drag A to B, 10 times": "{key} → из A в B, 10 раз"})
