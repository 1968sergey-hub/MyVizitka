# Моя визитка — MyVizitka Desktop

![MyVizitka](icon.png)

**Версия 1.0.0 · Windows 10/11 x64**

Автономный редактор цифровых, печатных и анимированных визиток. Создавайте свой дизайн, обменивайтесь контактами и готовьте макеты для печати.

## Возможности

- QR-коды контактов (vCard), импорт и экспорт VCF, сканирование QR с веб-камеры.
- Визуальный конструктор двух сторон визитки: фото, логотип, фон, текст, шрифты, расположение и размеры элементов.
- Четыре базовых стиля, настройка дизайна, библиотека визиток и шаблоны.
- Экспорт PDF, PNG, SVG и MP4, подготовка к двусторонней печати.
- Обмен резервными копиями с Android-версией, автоматическое и ручное резервное копирование.
- Интерфейс и справка на русском и английском языках. Без обязательной регистрации и рекламы.

## Скриншоты / Screenshots

### Главное окно / Main window

![Главное окно MyVizitka — Main window](screenshots/01-premium.png)

*Библиотека визиток, редактор контактов и предварительный просмотр. / Card library, contact editor and live preview.*

### Визуальный конструктор / Visual card designer

![Визуальный конструктор — Visual card designer](screenshots/05-designer.png)

*Линейки, слои, размеры в миллиметрах, положение и прозрачность элементов. / Rulers, layers, millimetre-based sizing, positioning and opacity.*

### Четыре стиля / Four card styles

| Премиальный / Premium | Минималистичный / Minimal |
| --- | --- |
| [![Premium](screenshots/01-premium.png)](screenshots/01-premium.png) | [![Minimal](screenshots/02-minimal.png)](screenshots/02-minimal.png) |
| **Деловой / Business** | **Творческий / Creative** |
| [![Business](screenshots/03-business.png)](screenshots/03-business.png) | [![Creative](screenshots/04-creative.png)](screenshots/04-creative.png) |

### Профессиональная печать / Professional printing

![Профессиональная печать — Professional printing](screenshots/06-print.png)

*Раскладка на листе А4, метки реза, вылеты, безопасная зона и настройки оборота. / A4 sheet layout, crop marks, bleed, safe area and duplex alignment.*

### Дополнительные возможности / More features

| Каталог шрифтов / Font browser | QR-код контакта / Contact QR code |
| --- | --- |
| [![Font browser](screenshots/09-fonts.png)](screenshots/09-fonts.png) | [![Contact QR](screenshots/11-qr.png)](screenshots/11-qr.png) |
| **Оборотная сторона / Back side** | **Обмен с Android / Android exchange** |
| [![Back side](screenshots/07-back-side.png)](screenshots/07-back-side.png) | [![Android exchange](screenshots/10-android-exchange.png)](screenshots/10-android-exchange.png) |

### Видео и анимация / Video and animation

| Золотой блик / Golden shine | Переворот / Flip |
| --- | --- |
| ![Golden shine animation](screenshots/14-golden-shine.gif) | ![Flip animation](screenshots/15-flip.gif) |

*Шестисекундные циклы анимации, созданные штатным модулем MyVizitka на основе изображений визитки. / Six-second animation loops rendered with the MyVizitka animation engine from card screenshots.*

[Окно анимации: золотой блик / Golden shine controls](screenshots/12-animation-shine.png) · [Окно анимации: переворот / Flip controls](screenshots/13-animation-flip.png)

### Английский интерфейс / English interface

![English interface](screenshots/08-english.png)

## Скачать и установить

Готовые сборки будут размещаться в разделе **Releases** этого репозитория.

- `MyVizitka_1.0_Setup_x64.exe` — установщик.
- `MyVizitka_1.0_Portable_x64.zip` — портативная сборка. Распакуйте весь архив, включая папку `_internal`, и запустите `MyVizitka.exe`.

Программа хранит визитки в `%LOCALAPPDATA%\MyVizitkaDesktop`, в том числе при запуске портативной сборки. Перед обновлением сделайте резервную копию. Сборка не имеет цифровой подписи Windows.

## Запуск из исходного кода

Требуется 64-битный Python для Windows, совместимый с указанными в requirements.txt зависимостями.

1. Распакуйте исходники в отдельную папку.
2. Запустите `install.cmd`.
3. Запустите `start.cmd`.

Для сборки EXE используйте `build_exe.cmd`, для установщика — `build_setup.cmd` (требуется Inno Setup). Подробности: [инструкция по сборке](README_BUILD_RU.txt).

## English

MyVizitka is an offline business card editor for Windows 10/11 x64. Design digital and printable cards, generate contact QR codes, import and export VCF, manage templates, export PDF/PNG/SVG/MP4 and exchange backups with the Android app.

Use Releases for packaged Windows downloads when available. To run from source, execute `install.cmd` and then `start.cmd`.

## Автор и поддержка / Author and support

Сергей Терентьев / Sergey Terentyev

E-mail: bogdanoff0212@yandex.ru

## Лицензирование / Licensing

Отдельная лицензия на собственный код пока не указана. Указание публичной видимости репозитория не заменяет лицензию. Сторонние компоненты распространяются на своих условиях; см. [сведения о зависимостях](THIRD_PARTY.md).
