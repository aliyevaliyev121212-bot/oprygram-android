# OpryGram for Android

Открытый клиент **OpryGram**, собранный на базе [OwpenGram for Android](https://github.com/owpengram/owpengram-android-client) (форк официального [Telegram for Android](https://github.com/DrKLO/Telegram), лицензия GNU GPL v2 or later).

## Особенности
- Интерфейс Telegram Android `v13.2.1` (MTProto API layer 233):
  - плавающий нижний бар (`MainTabsActivity` / `GlassTabView`) с вкладками чатов, контактов/новостей, настроек и профиля;
  - поиск-пилюля в списке чатов;
  - сгруппированные карточки настроек с цветными иконками;
  - профиль с подарками, сеткой `#N`, кнопками действий и «Отправить подарки»;
  - стандартный шрифт и адаптивная тёмная/системная тема.
- **Мульти-сервер**: можно входить как в собственный сервер (`owpengram-server` по адресу `host:port`), так и в тестовый сервер или официальный Telegram.
- **Бесплатная облачная сборка APK** через GitHub Actions — без ПК и без нагрузки на память телефона.
- **Без Firebase / Google Play** (standalone-сборка, push через keep-alive).

## Как получить APK бесплатно прямо на телефон
1. Откройте вкладку **Actions** → **Build OpryGram APK**.
2. Нажмите **Run workflow** (или дождитесь автоматического запуска после пуша).
3. После завершения скачайте `OpryGram.apk` из раздела **Releases** (или **Artifacts**).

## Свой сервер (опционально)
Форк сервера уже доступен в вашем аккаунте: `aliyevaliyev121212-bot/owpengram-server`.
В приложении на экране выбора сервера нажмите **Добавить сервер** и введите `host:port` (или задайте переменные `DEFAULT_SERVER_HOST` / `DEFAULT_SERVER_PORT` в настройках репозитория перед сборкой).

## Лицензия и исходники
Этот проект распространяется под лицензией **GNU General Public License v2.0 or later** (см. `LICENSE`).
Исходный код базового клиента:
- [owpengram/owpengram-android-client](https://github.com/owpengram/owpengram-android-client)
- [TelegramMessenger/Telegram-Android](https://github.com/TelegramMessenger/Telegram-Android)
