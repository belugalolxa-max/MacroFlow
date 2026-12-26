def table(s):
    return dict(line.split("=", 1) for line in s.strip().splitlines())

NODES = table("""
Trigger=Запускает цепочку по горячей клавише: нажатие, удержание или вкл/выкл.
Pixel Trigger=Срабатывает, когда в заданной точке появляется нужный цвет.
Image Trigger=Срабатывает, когда на экране появляется картинка.
Timer Trigger=Запускает цепочку через равные промежутки времени.
Window Trigger=Срабатывает, когда нужное окно становится активным.
Mouse Click=Кликает выбранной кнопкой: один раз, дважды или с удержанием.
Mouse Hold=Зажимает кнопку мыши, пока её не отпустят.
Mouse Release=Отпускает зажатую кнопку мыши.
Mouse Move=Переносит курсор мгновенно или плавно по кривой.
Relative Move=Сдвигает мышь на dX и dY от текущей позиции.
Mouse Drag=Перетаскивает из первой точки во вторую.
Mouse Scroll=Прокручивает колёсико вверх или вниз.
Key Press=Коротко нажимает клавишу или сочетание.
Key Hold=Зажимает клавишу, например Shift или W.
Key Release=Отпускает зажатую клавишу.
Type Text=Печатает текст по одному символу.
Clipboard=Копирует текст, вставляет его или читает буфер в переменную.
Delay=Пауза случайной длины в заданных пределах.
Loop=Повторяет ветку Body нужное число раз, затем идёт в Completed.
While=Повторяет Body, пока картинка или цвет есть либо отсутствуют.
Variable=Задаёт числовую переменную или прибавляет к ней.
Condition=Ветвится по счётчику, переменной или результату поиска.
Random Branch=Выбирает один из выходов по заданным шансам.
Sub-Macro=Выполняет другой макрос и возвращается обратно.
Image Search=Ищет картинку на экране и ветвится по результату.
Pixel Color Check=Сравнивает цвет пикселя с заданным.
Wait For=Ждёт картинку или цвет не дольше таймаута.
OCR Search=Ищет текст в области экрана.
Window Focus=Разворачивает и активирует нужное окно.
Launch App=Открывает программу, файл или выполняет команду.
Play Sound=Подаёт звуковой сигнал.
Notification=Показывает уведомление Windows.
Stop Macro=Завершает выполнение макроса.
""")

FIELDS = table("""
hotkey=Клавиша запуска, например F6 или ctrl+q.
mode=Press: один проход. Hold: пока клавиша зажата. Toggle: повтор до второго нажатия.
button=Какая кнопка мыши используется.
action=Что именно сделать этим действием.
hold=Сколько миллисекунд держать кнопку при действии Hold.
target=Заданные координаты или место последней найденной цели.
x=Горизонтальная координата на экране в пикселях.
y=Вертикальная координата на экране в пикселях.
pick=Выбрать точку прямо на экране.
x2=Горизонтальная координата конечной точки.
y2=Вертикальная координата конечной точки.
pick2=Выбрать конечную точку на экране.
offset=Случайный разброс точки в пикселях.
motion=Instant: мгновенно. Human: плавно по кривой.
duration=Длительность движения в миллисекундах.
count=Число повторов. Для цикла 0 означает бесконечно.
direction=Направление прокрутки.
ticks=Число щелчков колёсика.
key=Название клавиши или сочетание через плюс.
min=Нижняя граница случайной паузы, мс.
max=Верхняя граница случайной паузы, мс.
text=Текст для ввода, поиска или уведомления.
var=Имя переменной.
color=Цвет в формате #rrggbb.
tolerance=Допустимое отклонение каждого канала цвета.
image=Картинка-образец: снять с экрана или выбрать файл.
confidence=Минимальное совпадение с образцом в процентах.
region=Область поиска. Меньшая область работает быстрее.
click=Кликнуть в центр найденной картинки.
what=Что отслеживать: цвет пикселя или картинку.
until=Повторять, пока объект есть (Present) или пока его нет (Absent).
timeout=Сколько секунд ждать.
every=Интервал между запусками.
unit=Единица интервала: секунды или минуты.
dx=Сдвиг по горизонтали, минус означает влево.
dy=Сдвиг по вертикали, минус означает вверх.
op=Set задаёт значение, Add прибавляет.
value=Число для переменной.
check=Какое условие проверить.
n=Число, с которым сравнивается условие.
a=Шанс выхода A.
b=Шанс выхода B.
c=Шанс выхода C.
macro=Макрос, который нужно вызвать.
lang=Язык распознавания текста.
command=Путь к файлу или команда.
freq=Высота сигнала в герцах.
ms=Длительность сигнала в миллисекундах.
title=Часть заголовка нужного окна.
""")

TABS = {"All": "Все действия.", "Triggers": "Что запускает макрос.", "Mouse": "Клики, движение и прокрутка.",
        "Keyboard": "Клавиши, текст и буфер обмена.", "Logic": "Паузы, циклы, условия и переменные.",
        "Vision": "Поиск картинок, цветов и текста на экране.", "System": "Окна, программы и уведомления."}

EN_N = table("""
Trigger=Runs the chain on a hotkey: press, hold or toggle.
Pixel Trigger=Fires when a color appears at a point.
Image Trigger=Fires when an image appears on screen.
Timer Trigger=Runs the chain at regular intervals.
Window Trigger=Fires when a window becomes active.
Color Area Trigger=Fires when enough pixels change inside an area.
Mouse Click=Clicks a mouse button.
Mouse Hold=Presses a button and keeps it down.
Mouse Release=Releases a held button.
Mouse Move=Moves the cursor, instantly or smoothly.
Relative Move=Moves the mouse by dX and dY.
Mouse Drag=Drags from one point to another.
Mouse Scroll=Scrolls the wheel.
Circle / Jitter=Small circular or random mouse movements.
Double Click=Two fast clicks with a set interval.
Key Press=Taps a key or combination.
Key Hold=Keeps a key down.
Key Release=Releases a held key.
Type Text=Types text character by character.
Clipboard=Copies, pastes or reads the clipboard.
Key Combo=Presses a ready-made shortcut.
Hold Key Until=Holds a key until a color or image appears.
Delay=Waits a random time within limits.
Loop=Repeats Body, then continues to Completed.
While=Repeats Body while something is present or absent.
Variable=Sets or increases a number.
Condition=Branches on a counter, variable or search.
Random Branch=Picks an output by chance.
Sub-Macro=Runs another macro and returns.
Break / Continue=Leaves a loop or skips to the next pass.
Math Operation=Adds, subtracts or multiplies a variable.
Comment=A sticky note for organizing the graph.
Image Search=Finds an image on screen.
Pixel Color Check=Compares a pixel with a color.
Wait For=Waits for an image or color to appear.
OCR Search=Finds text in a screen area.
Wait Until Gone=Waits for an image or color to disappear.
Window Focus=Brings a window to the front.
Launch App=Opens a program, file or command.
Play Sound=Plays a beep.
Notification=Shows a Windows notification.
Stop Macro=Ends the macro.
Close / Kill=Closes a window or kills a process.
Set Clipboard=Puts text on the clipboard.
Paste Clipboard=Pastes with Ctrl+V.
""")
EN_F = table("""
hotkey=Start key, for example F6.
mode=How the action behaves.
button=Mouse button to use.
action=What this node does.
hold=How long to hold, ms.
target=Set coordinates or the last found target.
x=Horizontal screen coordinate.
y=Vertical screen coordinate.
pick=Choose the point on screen.
x2=End X coordinate.
y2=End Y coordinate.
pick2=Choose the end point.
offset=Random spread in pixels.
motion=Instant or along a smooth curve.
duration=How long it takes, ms.
count=Repeat count. For loops 0 means forever.
direction=Scroll direction.
ticks=Wheel notches.
key=Key name or combo joined with plus.
min=Shortest random time, ms.
max=Longest random time, ms.
text=Text to use.
var=Variable name.
color=Color as #rrggbb.
tolerance=Allowed difference per channel.
image=Template picture.
confidence=Minimum match in percent.
region=Screen area to use.
click=Click the center of the match.
what=Watch a pixel or an image.
until=Repeat while present or absent.
timeout=Seconds to wait.
every=Time between runs.
unit=Seconds or minutes.
dx=Horizontal shift, negative is left.
dy=Vertical shift, negative is up.
op=Operation to apply.
value=Number to use.
check=Condition to test.
n=Number to compare with.
a=Chance of output A.
b=Chance of output B.
c=Chance of output C.
macro=Macro to call.
lang=Recognition language.
command=File path or command.
freq=Pitch in hertz.
ms=Sound length, ms.
title=Part of the window title.
percent=Share of pixels that must change.
radius=Movement radius in pixels.
interval=Pause between the clicks.
combo=Pick from the list or type your own.
name=Window title or process name such as game.exe.
""")
NODES.update(table("""
Color Area Trigger=Срабатывает, когда в области меняется заданная доля пикселей.
Circle / Jitter=Микродвижения мышью по кругу или случайно.
Double Click=Два быстрых клика с заданным интервалом.
Key Combo=Нажимает готовое сочетание клавиш.
Hold Key Until=Держит клавишу, пока не появится цвет или картинка.
Break / Continue=Выходит из цикла или переходит к следующему проходу.
Math Operation=Складывает, вычитает или умножает переменную.
Comment=Заметка-стикер для порядка на схеме.
Wait Until Gone=Ждёт, пока цвет или картинка исчезнет.
Close / Kill=Закрывает окно или завершает процесс.
Set Clipboard=Кладёт текст в буфер обмена.
Paste Clipboard=Вставляет через Ctrl+V.
"""))
FIELDS.update(table("""
percent=Какая доля пикселей должна измениться.
radius=Радиус движения в пикселях.
interval=Пауза между кликами.
combo=Выберите из списка или впишите свою.
name=Заголовок окна или имя процесса, например game.exe.
"""))
UI_TEXT = {"Run": ("Starts this macro.", "Запускает открытый макрос."), "Stop": ("Stops the macro now.", "Останавливает макрос."),
    "Status": ("What the engine is doing.", "Что делает движок."), "Settings": ("Language, panic key, grid, import and export.", "Язык, клавиша остановки, сетка, импорт и экспорт."),
    "Search macros...": ("Filters macros by name.", "Фильтрует макросы по названию."), "New Macro": ("Creates an empty macro or one from a template.", "Создаёт пустой макрос или из шаблона."),
    "Macro": ("Click to open, right-click to rename or delete.", "ЛКМ открывает, ПКМ переименовывает или удаляет."),
    "Minimize": ("Send to the taskbar.", "Убрать на панель задач."), "Full screen (F11)": ("Toggle full screen.", "Развернуть или вернуть окно."), "Close": ("Stop the macro and exit.", "Остановить макрос и выйти."),
    "Duplicate": ("Copy this node.", "Создать копию ноды."), "Delete": ("Remove the node and its links. Delete or Backspace removes all selected nodes; Ctrl+A selects all.",
        "Удалить ноду и связи. Delete или Backspace удаляет все выделенные ноды; Ctrl+A выделяет все.")}
UI_TEXT.update({"Target Window": ("Limits the macro to one window: points follow it, and the macro pauses while another window is active.",
        "Привязывает макрос к окну: точки двигаются вместе с ним, а пока активно другое окно, макрос стоит на паузе."),
    "Pick Window": ("Click the window you want. Esc or right click cancels.", "Кликните по нужному окну. Esc или ПКМ отменяет."),
    "Refresh list": ("Reads the open windows again.", "Заново читает список открытых окон.")})
TAB_EN = {"All": "Every action.", "Triggers": "What starts a macro.", "Mouse": "Clicks and movement.", "Keyboard": "Keys, text and clipboard.",
          "Logic": "Delays, loops and variables.", "Vision": "Images, colors and text on screen.", "System": "Windows and programs."}

def desc(key):
    from ui import i18n
    ru = i18n.LANG == "ru"
    kind, _, name = key.partition(":")
    if kind == "u":
        return UI_TEXT[name][ru]
    return {"n": (EN_N, NODES), "f": (EN_F, FIELDS), "t": (TAB_EN, TABS)}[kind][ru][name]
EN_N['Process Trigger'] = 'Fires when a program starts or closes.'
NODES['Process Trigger'] = 'Срабатывает при запуске или закрытии программы.'
EN_N['Idle Trigger'] = 'Fires after N seconds without mouse or keyboard input. Input sent by the macro restarts the count.'
NODES['Idle Trigger'] = 'Срабатывает после N секунд без мыши и клавиатуры. Ввод самого макроса тоже сбрасывает отсчёт.'
EN_N['Mouse Pattern'] = 'Sweeps the cursor in a spiral or grid around a point.'
NODES['Mouse Pattern'] = 'Обводит курсором спираль или сетку вокруг точки.'
EN_N['Click Color'] = 'Finds the first pixel of a color in an area and clicks it.'
NODES['Click Color'] = 'Находит первый пиксель цвета в области и кликает по нему.'
EN_N['Key Spam'] = 'Presses a key rapidly for a set time.'
NODES['Key Spam'] = 'Быстро нажимает клавишу заданное время.'
EN_N['Wait For Key'] = 'Pauses until you press the key.'
NODES['Wait For Key'] = 'Ставит макрос на паузу, пока вы не нажмёте клавишу.'
EN_N['Switch'] = 'Sends the flow to output 1, 2 or 3 by counter, chance or variable. For a variable, any other value goes to 3.'
NODES['Switch'] = 'Выбирает выход 1, 2 или 3 по счётчику, случайно или по переменной. Любое другое значение переменной идёт в 3.'
EN_N['Cooldown'] = 'Lets the flow through at most once every N seconds.'
NODES['Cooldown'] = 'Пропускает не чаще одного раза в N секунд.'
EN_N['Count Images'] = 'Counts matches of an image, saves the number and compares it with N.'
NODES['Count Images'] = 'Считает совпадения картинки, сохраняет число и сравнивает с N.'
EN_N['Screenshot'] = 'Saves the area to the screenshots folder.'
NODES['Screenshot'] = 'Сохраняет область экрана в папку screenshots.'
EN_N['Media Control'] = 'Volume, mute and media keys.'
NODES['Media Control'] = 'Громкость, отключение звука и медиаклавиши.'
EN_N['HTTP Request'] = 'Sends GET or POST, for example to a Telegram or Discord webhook. {name} inserts a variable.'
NODES['HTTP Request'] = 'Отправляет GET или POST, например в Telegram или вебхук Discord. {имя} подставляет переменную.'
EN_F['event'] = 'Start or exit of the process.'
FIELDS['event'] = 'Запуск или закрытие процесса.'
EN_F['seconds'] = 'Time in seconds.'
FIELDS['seconds'] = 'Время в секундах.'
EN_F['pattern'] = 'Shape of the sweep.'
FIELDS['pattern'] = 'Форма обхода.'
EN_F['step'] = 'Distance between points.'
FIELDS['step'] = 'Расстояние между точками.'
EN_F['delay'] = 'Pause at each point, ms.'
FIELDS['delay'] = 'Пауза в каждой точке, мс.'
EN_F['pickc'] = 'Take the color from the screen.'
FIELDS['pickc'] = 'Взять цвет с экрана.'
EN_F['cps'] = 'Presses per second, up to 200. The real rate depends on the PC.'
FIELDS['cps'] = 'Нажатий в секунду, до 200. Реальная частота зависит от ПК.'
EN_F['source'] = 'What selects the output.'
FIELDS['source'] = 'Что выбирает выход.'
EN_F['times'] = 'How many times to press.'
FIELDS['times'] = 'Сколько раз нажать.'
EN_F['method'] = 'Request type.'
FIELDS['method'] = 'Тип запроса.'
EN_F['url'] = 'Address starting with http or https. Saved in the macro file, including tokens.'
FIELDS['url'] = 'Адрес с http или https. Хранится в файле макроса вместе с токенами.'
EN_F['body'] = 'JSON or a=1&b=2. Used with POST.'
FIELDS['body'] = 'JSON или a=1&b=2. Только для POST.'
UI_TEXT["Rename macro"] = ("Give the macro a new name.", "Дать макросу новое имя.")
UI_TEXT["Delete macro"] = ("Delete this macro file.", "Удалить файл макроса.")

UI_TEXT.update({'Loop Thread': ('Returns execution to an earlier node. Click to set it up.', 'Возвращает выполнение к более ранней ноде. Нажмите для настройки.'), 'Loop Mode': ('Infinite and Until Stop repeat until you stop the macro; Count repeats N times.', '«Бесконечно» и «До остановки» повторяют, пока вы не остановите макрос; «Число» повторяет N раз.'), 'Loop Count': ('How many times the thread sends execution back.', 'Сколько раз нить возвращает выполнение назад.'), 'Loop Delay': ('Pause before each return, at least 2 ms.', 'Пауза перед каждым возвратом, не меньше 2 мс.'), 'Delete Loop': ('Removes the loop thread. Nodes stay.', 'Убирает нить цикла. Ноды остаются.'), 'Chain': ('Connects selected nodes in order.', 'Соединяет выделенные ноды по порядку.'), 'Chain & Loop': ('Connects in order and loops back to the start.', 'Соединяет по порядку и зацикливает на начало.')})
UI_TEXT.update({"Delete Link": ("Removes the closing thread. Nodes stay.", "Убирает замыкающую нить. Ноды остаются."), "Loop Mode": ("Infinite runs until Stop; Count repeats N times.", "«Бесконечно» крутит до остановки; «Число» повторяет N раз.")})
UI_TEXT.update({"Loop Thread": ("This wire is part of a loop. Click to set up the whole ring.", "Эта нить входит в кольцо. Нажмите, чтобы настроить всё кольцо."), "Delete Loop": ("Removes the closing wire. Nodes and other wires stay.", "Убирает замыкающую нить. Ноды и остальные связи остаются.")})
UI_TEXT.update({"Record": ("Records clicks and keys into a new macro.", "Записывает клики и клавиши в новый макрос.")})
UI_TEXT["Duplicate"] = ("Copy this node. Ctrl+A selects all nodes; Ctrl+D copies the selected ones and the links between them.",
                        "Создать копию ноды. Ctrl+A выделяет все ноды; Ctrl+D копирует выделенные и связи между ними.")
UI_TEXT.update({
    "Previous type": ("Show settings of the previous node type in the selection.", "Настройки предыдущего типа нод из выделения."),
    "Next type": ("Show settings of the next node type in the selection.", "Настройки следующего типа нод из выделения."),
    "Selected type": ("Changes apply to all selected nodes of this type. Wheel or arrow keys switch types.", "Изменения применяются ко всем выделенным нодам этого типа. Колесо или стрелки листают типы."),
    "Values differ": ("The nodes have different values. Changing this field sets one value for all.", "У нод разные значения. Изменение поля задаст всем одно."),
})
