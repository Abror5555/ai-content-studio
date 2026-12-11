const uz = {
  appName: "AI Kontent Studiya",
  nav: { dashboard: "Bosh sahifa", images: "Rasmlar", videos: "Videolar", planner: "Reja (Claude)", montage: "Montaj", publish: "Joylash", library: "Kutubxona", settings: "Sozlamalar" },
  common: {
    generate: "Yaratish", generating: "Yaratilmoqda...", save: "Saqlash", delete: "O'chirish", cancel: "Bekor qilish",
    loading: "Yuklanmoqda...", error: "Xato", done: "Tayyor", running: "Bajarilmoqda", queued: "Navbatda",
    contentLanguage: "Kontent tili", contentLanguageHint: "Matn, ovoz va subtitrlar shu tilda yaratiladi",
    aspect: "Format", prompt: "Prompt", idea: "G'oya", style: "Uslub", enhance: "Claude bilan promptni yaxshilash",
    enhanceNow: "Promptni yaxshilash", count: "Soni", provider: "Provayder", open: "Ochish", download: "Yuklab olish",
    select: "Tanlash", selected: "Tanlandi", empty: "Hozircha hech narsa yo'q", seconds: "soniya", upload: "Fayl yuklash",
    notConfigured: "Sozlanmagan", configured: "Sozlangan", backendOffline: "Backend bilan aloqa yo'q. Sozlamalarda manzilni tekshiring.",
    useInMontage: "Montajga qo'shish", publish: "Joylash", short: "Shorts (9:16)", long: "Uzun video (16:9)", square: "Kvadrat (1:1)",
  },
  dashboard: {
    title: "Kontent zavodi", subtitle: "G'oyadan YouTube va Instagram'gacha: rasm, video, montaj va joylash bitta joyda.",
    providers: "Ulangan xizmatlar", recent: "So'nggi fayllar", jobs: "Vazifalar", quickStart: "Tez boshlash",
    qsImage: "Rasm yaratish", qsShort: "Shorts rejalash", qsMontage: "Montaj qilish",
  },
  images: { title: "Rasm yaratish", subtitle: "OpenAI (gpt-image-1) yoki Gemini orqali", placeholder: "Masalan: tog' etagidagi qadimiy Buxoro ko'chasi, kechki quyosh" },
  videos: {
    title: "Qisqa video (Veo)", subtitle: "Google Veo 4-8 soniyalik klip yaratadi", duration: "Davomiylik", negative: "Bo'lmasligi kerak",
    costNote: "Veo pullik: har bir soniya uchun Google hisobingizdan to'lov olinadi.", placeholder: "Masalan: kichik robot quyosh chiqishida maysazorda yuguradi",
  },
  planner: {
    title: "Claude bilan video rejasi", subtitle: "Mavzuni yozing, Claude uni sahnalarga bo'ladi, Veo har bir sahnani yaratadi va montaj avtomatik bo'ladi.",
    topic: "Mavzu", targetLength: "Taxminiy uzunlik", makePlan: "Reja tuzish", scenes: "Sahnalar", narration: "Matn / ovoz", onScreen: "Ekrandagi yozuv",
    transition: "O'tish", generateAll: "Barcha sahnalarni yaratish va montaj qilish", burnSubs: "Subtitrlarni videoga yozish", music: "Fon musiqasi (ixtiyoriy)",
    estimate: "Veo uchun jami: {n} soniya video", placeholder: "Masalan: Buxoroning 5 ta eng qadimiy obidasi haqida qisqa video",
  },
  montage: {
    title: "Montaj", subtitle: "Klip va rasmlarni tartiblang, o'tishlarni tanlang va bitta videoga yig'ing.", library: "Kutubxonadan tanlang", timeline: "Montaj ketma-ketligi",
    duration: "Davomiylik (rasm uchun)", caption: "Subtitr", audio: "Audio", audioMode: "Audio rejimi", audioMix: "Fon musiqasi sifatida", audioReplace: "Klip ovozini almashtirish",
    volume: "Ovoz balandligi", render: "Videoni yig'ish", up: "Yuqoriga", down: "Pastga", remove: "Olib tashlash", none: "Yo'q",
  },
  publish: {
    title: "Joylash", subtitle: "YouTube (Shorts va uzun video) va Instagram'ga yuborish", file: "Fayl", youtube: "YouTube", instagram: "Instagram",
    titleField: "Sarlavha", description: "Tavsif", tags: "Teglar (vergul bilan)", privacy: "Ko'rinish", private: "Yopiq", unlisted: "Havola orqali", public: "Ochiq",
    asShorts: "Shorts sifatida", forKids: "Bolalar uchun mo'ljallangan", writeWithClaude: "Claude bilan matn yozish", summary: "Video haqida qisqacha",
    uploadYoutube: "YouTube'ga yuklash", publishInstagram: "Instagram'ga joylash", caption: "Izoh",
    ytNote: "Google tekshiruvidan o'tmagan ilovada videolar yopiq (private) yuklanadi va kuniga taxminan 6 ta limit bor.",
    igNote: "Instagram Business/Creator hisob, Facebook sahifa va ochiq backend manzili (PUBLIC_BASE_URL) kerak.",
    connected: "Ulangan", notConnected: "Ulanmagan", connect: "YouTube'ni ulash", disconnect: "Uzish",
  },
  library: { title: "Kutubxona", all: "Hammasi", image: "Rasmlar", video: "Videolar", audio: "Audio" },
  settings: {
    title: "Sozlamalar", uiLanguage: "Ilova tili", backendUrl: "Backend manzili", backendHint: "Kompyuterda http://localhost:8000, telefonda kompyuteringizning IP manzili (masalan http://192.168.1.10:8000)",
    token: "Kirish kaliti (APP_ACCESS_TOKEN)", defaultContentLanguage: "Standart kontent tili", saved: "Saqlandi", test: "Aloqani tekshirish", ok: "Aloqa bor", keysNote: "API kalitlari faqat backend'dagi .env faylida saqlanadi, ilovada emas.",
  },
};
export default uz;
export type Messages = typeof uz;
