import type { Messages } from "./uz";

const ru: Messages = {
  appName: "AI Контент Студия",
  nav: { dashboard: "Главная", images: "Изображения", videos: "Видео", planner: "План (Claude)", montage: "Монтаж", publish: "Публикация", library: "Библиотека", settings: "Настройки" },
  common: {
    generate: "Создать", generating: "Создаётся...", save: "Сохранить", delete: "Удалить", cancel: "Отмена",
    loading: "Загрузка...", error: "Ошибка", done: "Готово", running: "Выполняется", queued: "В очереди",
    contentLanguage: "Язык контента", contentLanguageHint: "Текст, озвучка и субтитры будут на этом языке",
    aspect: "Формат", prompt: "Промпт", idea: "Идея", style: "Стиль", enhance: "Улучшить промпт с Claude",
    enhanceNow: "Улучшить промпт", count: "Количество", provider: "Провайдер", open: "Открыть", download: "Скачать",
    select: "Выбрать", selected: "Выбрано", empty: "Пока ничего нет", seconds: "сек", upload: "Загрузить файл",
    notConfigured: "Не настроено", configured: "Настроено", backendOffline: "Нет связи с backend. Проверьте адрес в настройках.",
    useInMontage: "В монтаж", publish: "Опубликовать", short: "Shorts (9:16)", long: "Длинное видео (16:9)", square: "Квадрат (1:1)",
  },
  dashboard: {
    title: "Контент-фабрика", subtitle: "От идеи до YouTube и Instagram: изображения, видео, монтаж и публикация в одном месте.",
    providers: "Подключённые сервисы", recent: "Последние файлы", jobs: "Задачи", quickStart: "Быстрый старт",
    qsImage: "Создать изображение", qsShort: "Спланировать Shorts", qsMontage: "Смонтировать",
  },
  images: { title: "Создание изображений", subtitle: "Через OpenAI (gpt-image-1) или Gemini", placeholder: "Например: старинная улица Бухары на закате" },
  videos: {
    title: "Короткое видео (Veo)", subtitle: "Google Veo создаёт клип 4-8 секунд", duration: "Длительность", negative: "Чего не должно быть",
    costNote: "Veo платный: каждая секунда видео оплачивается с вашего аккаунта Google.", placeholder: "Например: маленький робот бежит по лугу на рассвете",
  },
  planner: {
    title: "План видео с Claude", subtitle: "Напишите тему: Claude разобьёт её на сцены, Veo создаст каждую, монтаж выполнится автоматически.",
    topic: "Тема", targetLength: "Примерная длина", makePlan: "Составить план", scenes: "Сцены", narration: "Текст / озвучка", onScreen: "Текст на экране",
    transition: "Переход", generateAll: "Создать все сцены и смонтировать", burnSubs: "Вшить субтитры в видео", music: "Фоновая музыка (необязательно)",
    estimate: "Всего для Veo: {n} сек видео", placeholder: "Например: короткое видео о 5 древнейших памятниках Бухары",
  },
  montage: {
    title: "Монтаж", subtitle: "Расставьте клипы и изображения, выберите переходы и соберите одно видео.", library: "Выберите из библиотеки", timeline: "Последовательность",
    duration: "Длительность (для изображения)", caption: "Субтитр", audio: "Аудио", audioMode: "Режим аудио", audioMix: "Как фоновая музыка", audioReplace: "Заменить звук клипов",
    volume: "Громкость", render: "Собрать видео", up: "Вверх", down: "Вниз", remove: "Убрать", none: "Нет",
  },
  publish: {
    title: "Публикация", subtitle: "Отправка на YouTube (Shorts и длинные видео) и в Instagram", file: "Файл", youtube: "YouTube", instagram: "Instagram",
    titleField: "Заголовок", description: "Описание", tags: "Теги (через запятую)", privacy: "Доступ", private: "Закрытый", unlisted: "По ссылке", public: "Открытый",
    asShorts: "Как Shorts", forKids: "Для детей", writeWithClaude: "Написать текст с Claude", summary: "Кратко о видео",
    uploadYoutube: "Загрузить на YouTube", publishInstagram: "Опубликовать в Instagram", caption: "Подпись",
    ytNote: "В приложении без проверки Google видео загружаются закрытыми (private), лимит около 6 видео в день.",
    igNote: "Нужны аккаунт Instagram Business/Creator, страница Facebook и публичный адрес backend (PUBLIC_BASE_URL).",
    connected: "Подключено", notConnected: "Не подключено", connect: "Подключить YouTube", disconnect: "Отключить",
  },
  library: { title: "Библиотека", all: "Все", image: "Изображения", video: "Видео", audio: "Аудио" },
  settings: {
    title: "Настройки", uiLanguage: "Язык приложения", backendUrl: "Адрес backend", backendHint: "На компьютере http://localhost:8000, на телефоне IP вашего компьютера (например http://192.168.1.10:8000)",
    token: "Ключ доступа (APP_ACCESS_TOKEN)", defaultContentLanguage: "Язык контента по умолчанию", saved: "Сохранено", test: "Проверить связь", ok: "Связь есть", keysNote: "API-ключи хранятся только в файле .env на backend, не в приложении.",
  },
};
export default ru;
