# Muloqot · Telegram AI boshqaruv paneli

Bitta administrator bir nechta Telegram akkauntini boshqaradi. Har bir loyiha o‘z vazifasi, bilim bazasi, suhbat xotirasi va javob limitiga ega. Umumiy tizim ko‘rsatmasi barcha loyihalarga qo‘shiladi.

## Panelni ishga tushirish

Linux, Python 3.11+ va FTS5 bilan yig‘ilgan SQLite kerak. Ovozli xabarlar uchun FFmpeg kerak. Ubuntu’da `sudo apt install ffmpeg` bilan o‘rnating. Docker obraziga FFmpeg kiritilgan. Yangi muhitda quyidagilarni bajaring.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp -n .env.example .env
```

`.env` ichida bir marta `API_ID`, `API_HASH`, `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL` va `AI_PROVIDER=openai` ni sozlang. Provayder OpenAI Chat Completions formatini qabul qilishi kerak. Bir nechta kalit yoki qo‘shimcha modellarni mos ravishda `AI_API_KEY` va `AI_MODELS` ga vergul bilan ajratib yozish mumkin.

```bash
./run.sh
```

[Panelni oching](http://127.0.0.1:8000). Boshqa port uchun `./run.sh --port 9000` ishlating. Admin paroli birinchi ishga tushganda `panel-data/admin-password` faylida yaratiladi. Uni serverdagi hisobingiz orqali ko‘ring. O‘z parolingizni belgilash uchun `.env` da `PANEL_PASSWORD` ni kiriting (12–256 bayt) va serverni qayta ishga tushiring. Yangi kirish oldingi brauzer sessiyasini yopadi. Paneldan chiqish faol loyihalarni to‘xtatmaydi.

## GitHub orqali avtomatik deploy

`main` ga push qilinganda GitHub Actions testlar, qamrov, hujjatlar, Docker va skriptlarni tekshiradi. Tekshiruvlar o‘tsa, `serfayz` muhiti VPS ga commit SHA sini yuboradi. Server GitHub dan joriy `main` ni oladi, SHA mosligini tekshiradi va [panelni](https://tgai.ozodbek.codes) yangilaydi. Pull request va `develop` faqat tekshiriladi. [Ishga tushishlar tarixi](https://github.com/ozodbek23072004/dasturiy-taminot-tizimlarini-loyihalash/actions/workflows/ci.yml).

## VPS ga qo‘lda yangilanish chiqarish

`telegram_userbot` papkasidan ishga tushiring. SSH uchun `serfayz` manzili va kalit orqali parolsiz ulanish, mahalliy `.venv` ichida sinov kutubxonalari va Node.js kerak.

```bash
./deploy.sh --check
./deploy.sh
```

Birinchi buyruq mahalliy testlarni, JavaScript sintaksisini, VPS kutubxonalarini, baza nusxasida migratsiyani va ishlayotgan panelni tekshiradi. Ikkinchisi shu tekshiruvlardan keyin o‘zgargan kodni o‘rnatadi. Bir xil versiya qayta ishga tushirilmaydi.

- Skript SSH orqali `~/apps/telegram-userbot` ichidagi mavjud `telegram-userbot.service` xizmatini yangilaydi. Faqat `requirements.txt` va `app/` ichidagi Python, HTML, CSS, JavaScript hamda SVG fayllari yuboriladi. Gitga hali qo‘shilmagan kod ham kiradi. Mahalliy `.env`, baza va sessiyalar ko‘chirilmaydi.
- Serverda `code/.env` saqlanadi. Bog‘liqliklar o‘zgarsa, alohida virtual muhit yaratiladi. Xizmat qisqa muddatga to‘xtaydi. Eski kod va `runtime/panel-data` nusxasi `.deploy-*/previous/` ichiga olinadi.
- Yangi xizmat yoki [panel](https://tgai.ozodbek.codes) tekshiruvdan o‘tmasa, oldingi kod va Python muhiti tiklanadi. Yangi xabarlarni yo‘qotmaslik uchun ishchi baza avtomatik almashtirilmaydi. Baza o‘zgarishlari eski versiya bilan mos bo‘lishi kerak.
- Zaxiralar avtomatik o‘chirilmaydi. Diskdagi bo‘sh joyni kuzating. `.venv` havolasi foydalanayotgan papkani o‘chirmang.

## Yangi loyihani ulash

1. **Raqam** bosqichida o‘zingiz boshqaradigan Telegram akkaunti raqamini xalqaro formatda yozing. Bir akkaunt bitta loyihaga ulanadi.
2. **Kod** bosqichida Telegram yuborgan kodni kiriting. Ikki bosqichli himoya yoqilgan bo‘lsa, shu yerda parol so‘raladi. Kod uchun 5 daqiqa, tasdiqlangandan keyin sozlash uchun 30 daqiqa ajratiladi.
3. **Vazifa** bosqichida nom va AI nima qilishi kerakligini yozing. Do‘kon, klinika yoki xizmat namunasini moslashtirish mumkin. Modelni bo‘sh qoldirsangiz, umumiy model ishlaydi.
4. **Baza** bosqichida ixtiyoriy faylni tanlang va **Ishga tushirish** tugmasini bosing. AI shu paytdan kiruvchi shaxsiy xabarlarni qabul qiladi.

Loyiha kartasida **Sinash** tugmasi haqiqiy AI so‘rovini bajaradi. Javob Telegramga ketmaydi, suhbat tarixiga qo‘shilmaydi. **Pauza** Telegram ulanishini uzadi. **Yoqish** saqlangan sessiyani tiklaydi. Qalam belgisi orqali vazifa, model, nom yoki bazani almashtirish, bazani olib tashlash va loyihani o‘chirish mumkin. Telegram sessiyasi bekor bo‘lsa, **Qayta ulash** bilan o‘sha akkauntni ulang. O‘chirish paytida Telegramga ulanib bo‘lmasa, qurilmani Telegram sozlamalarida ham tekshiring.

**AI sozlamalari** bo‘limida **Modellarni olish** tugmasi provayderdan ro‘yxat so‘raydi. Matnli suhbatga mos va hisobingiz uchun ochiq modelni tanlang yoki ID sini yozing. Ro‘yxatga kirish ushbu model uchun kvota borligini kafolatlamaydi. Saqlangan umumiy ko‘rsatma keyingi AI so‘rovlarida ishlatiladi. Loyiha modeli umumiy modeldan ustun. Barcha loyihalar bir provayder va uning API kvotasini ishlatadi.

### Telegramni paneldan boshqarish

Faol loyiha kartasida **Telegramni boshqarish** tugmasini bosing. Oyna tepasida loyiha nomi va telefon raqamini tekshiring. Boshqa akkauntga o‘tish uchun oynani yoping va kerakli kartani tanlang. Pauzadagi loyihani avval **Yoqish** kerak. Bu AI javoblarini ham ishga tushiradi.

- **Chatlar** bo‘limida shaxsiy suhbat, guruh yoki kanalni tanlang. Ro‘yxatda yo‘q bo‘lsa, @username yoki Telegram ID kiriting. Xabarlar 20 tadan ochiladi. **Yangilash** belgisi yangi xabarlarni oladi. Media o‘rnida izoh yoki [Media] ko‘rinadi.
- Matnni yozib, yuborish belgisini bosing. Kanalda post joylash huquqi kerak. Chatlar orasida o‘tsangiz qoralama oynani yopguncha saqlanadi. Telegramga qo‘lda yuborgan xabarlaringiz AI arxiviga yozilmaydi.
- Xabar yoki kontakt yonidagi savatni bosing. Tanlangan akkauntni, manzilni va matnni tekshirib, 60 soniya ichida tasdiqlang. Xabar Telegram ruxsat bergan doirada hamma uchun o‘chiriladi. Mahalliy arxiv saqlanadi.
- **Kontaktlar** orqali foydalanuvchini @username yoki ID bilan qo‘shing. Kontaktni bosib yozishmani ochish mumkin.
- **Yaratish** bo‘limida yopiq superguruh yoki kanalni tanlab, nom bering. Natijada yangi manzilning ID raqami ko‘rinadi.
- **Profil** bo‘limida ism va familiyani saqlang yoki yangi rasmni tanlang. JPEG va PNG fayllari 2 MB va 20 megapikselgacha qabul qilinadi. O‘rnatishdan avval markaziy kesimni ko‘rasiz.

Panelga kirgan admin barcha faol akkauntlardagi bu amallarni bajara oladi. Saqlangan xabarlar va Telegram xizmat chati boshqaruv ro‘yxatiga kiritilmaydi. Admin parolini boshqalarga bermang. Tarmoq uzilganda takroran yuborishdan oldin Telegramdagi natijani tekshiring.

### AI ruxsatlari va kanal postlari

**Telegramni boshqarish → Chatlar** ro‘yxatida AI holatini ko‘ring. Suhbatni ochib, **AI yoqilgan** yoki **AI o‘chiq** tugmasi bilan ruxsatni almashtiring. Tanlov har bir loyiha va Telegram ID uchun alohida saqlanadi. Qo‘lda yozish imkoniyati saqlanadi.

- Shaxsiy chatlarda AI dastlab yoqilgan. O‘chirsangiz yangi xabarlar AI arxiviga olinmaydi, kutilayotgan eslatmalar bekor qilinadi. Direktorning davriy statistik hisobotlari **Hisobotlar** orqali alohida boshqariladi.
- Guruhlarda AI dastlab o‘chiq. Yoqilganda guruhdagi barcha mos matnli xabarlarga javob beradi. Kontakt, vaqt va loyiha limitlari amal qiladi. Guruh javoblariga shaxsiy tarix qo‘shilmaydi. Loyiha bilim bazasiga faqat ommaga chiqarish mumkin bo‘lgan ma’lumotlarni joylang.
- Kanalda post chiqarish uchun kanal egasi yoki post joylash huquqiga ega admin bo‘ling. **AI o‘chiq** tugmasini bosib yoqing. Pastki maydonga mavzu va faktlarni kiriting, **Post tayyorlash** tugmasini bosing. Qoralamani tahrirlang, yuborish belgisini bosing va kanal nomi bilan matnni tekshirib tasdiqlang. Yuborish belgisi maydondagi matnni aynan yuboradi. Kanal xabarlari avtomatik javobni ishga tushirmaydi.

Post ko‘rsatmalari [ijtimoiy tarmoqlarda tushunarli yozish tavsiyalari](https://www.local.gov.uk/our-support/communications-and-community-engagement/social-media-guidance-councillors/guide) asosida tuzildi. [Telegram ruxsatlari](https://core.telegram.org/constructor/chatAdminRights) bo‘yicha post huquqi tekshiriladi. Oddiy javob va qo‘lda post tayyorlashda internet qidiruvi ishlatilmaydi.

### Internetdan avtomatik kanal postlari

1. **Telegramni boshqarish → Chatlar** orqali kanalni oching va AI ni yoqing.
2. **Avtopost** bo‘limida mavzuni aniq yozing, masalan «Robototexnika va sanoatda avtomatlashtirish». Qidiruv manbasini tanlang. **Kunlik postlar soni** maydoniga son kiriting yoki **+ Vaqt qo‘shish** tugmasini bosing. Har bir post uchun paneldagi vaqt mintaqasida alohida vaqt belgilang. Masalan, bir kanalda 08:00, 12:30 va 19:00, boshqasida faqat 18:00. Savat tugmasi tanlangan vaqtni olib tashlaydi. Eski bir vaqtli jadvallar avtomatik saqlanadi.
3. **Qidirib sinash** orqali qoralamani tekshiring. Bu tugma jadvalni saqlamaydi va Telegramga yubormaydi. Haqiqiy nashr vaqtida tizim yangidan izlaydi.
4. **Har kuni tasdiqsiz joylash** belgisini qo‘ying va **Saqlash** ni bosing. To‘xtatish uchun belgini olib tashlab saqlang yoki shu kanal AI sini o‘chiring. AI ni qayta yoqsangiz, jadval alohida yoqiladi.

**Eng yangi xabarlar** rejimi so‘nggi yetti kun ichida chop etilgan maqolalarni yangisidan boshlab ko‘radi. Sana noma’lum yoki kelajakda bo‘lsa, maqola olinmaydi. AI mavzuga mos yangilikni tanlab, o‘zbekcha post tayyorlaydi.

**Internet** va **Eng yangi xabarlar** uchun [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search) ixtiyoriy. Kalitni serverdagi `.env` fayliga `TAVILY_API_KEY` sifatida qo‘shib panelni qayta ishga tushiring. Kalit bo‘lmasa, kvota tugasa, xizmat xato qaytarsa yoki foydalanish mumkin bo‘lgan yangi natija bo‘lmasa, dastur BBC, TechCrunch va UzDaily ochiq RSS tasmalaridan inglizcha kalit so‘zlar bo‘yicha izlaydi. Bu qidiruv faqat tasmalardagi sarlavha va qisqa tavsiflarni qamrab oladi. Mos material topilmasa, shu safar post chiqmaydi.

**Wikipedia** alohida rejim bo‘lib, maqolalarning kirish qismlaridan foydalanadi. Barcha rejimlarda AI provayderi va uning kvotasi kerak. Mavzuga maxfiy ma’lumot kiritmang.

**Rasmli avtopost** jadval bo‘yicha avtomatik ishlaydi. Dastur AI tanlagan maqolaning asosiy rasmini, so‘ng shu maqoladan Tavily, RSS yoki Wikipedia qaytargan rasmni tekshiradi. Mos JPEG, PNG yoki WebP topilsa, rasm va manbali matn bitta Telegram posti sifatida chiqadi. Rasm olinmasa yoki izoh 1024 UTF-16 birligidan oshsa, to‘liq matn yuboriladi. Sinov qoralamasi va qo‘lda yuborish matnli qoladi. Nashr rasmlari uchun qayta foydalanish huquqi avtomatik tekshirilmaydi.

Dastur havolani tanlangan natijadan oladi. AI manba mazmunini xato talqin qilishi mumkin. Qidiruv natijalari yetarli bo‘lmasa, AI noto‘g‘ri format qaytarsa yoki kanal huquqi yo‘qolsa, post yuborilmaydi. Sinovdan foydalaning.

Panel va loyiha faol bo‘lishi kerak. Jadval taxminan daqiqada bir tekshiriladi. Jadval saqlanganda o‘tib bo‘lgan soatlar ertadan, qolganlari bugundan ishlaydi. Faol jadvalda shu kunning kechikkan posti ulanish tiklanganda chiqishi mumkin. O‘tgan kunlar qoplanmaydi. Har bir belgilangan vaqt uchun kuniga bittadan urinish bor. Bitta urinishda yangi manba topilmasa ham qolgan vaqtlar ishlaydi. Xato yoki noaniq natija avtomatik takrorlanmaydi. Avtopost qayta ishlatmasligi uchun yuborish boshlangan manba URL manzili saqlanadi. Har bir vaqtning oxirgi natijasini ko‘rish uchun kanalni yangilab **Avtopost** bo‘limini oching.

### Suhbatlar va qayta aloqa

- Loyiha kartasida **Suhbatlar** ni oching. Ism, @username yoki Telegram ID bilan qidiring. Har bir suhbatda mijoz xabari, AI javobi, yuborilgan vaqti, fayldan o‘qilgan matn va qayta aloqa rejasi ko‘rinadi. **Avvalgi xabarlar** tugmasi bilan eski yozishmalarni oching. Javob berilmagan murojaat ham arxivga tushadi.
- Mijoz «Dushanba yozaman», «Ertaga soat 14 da yozing» yoki «2 soatdan keyin eslating» desa, tizim bir martalik vazifa yaratadi. Oddiy muddatlar mahalliy qoidalar bilan hisoblanadi. Boshqa ifodalar uchun AI kelajakdagi vaqtni ajratadi. Vaqt ko‘rsatilmasa soat 10:00 olinadi. Kun nomi bugunga mos kelsa va aniq vaqt bo‘lmasa, keyingi hafta olinadi. AI vaqtni xato tushunishi mumkin.
- **Suhbatlar → Rejalangan** orqali vaqt va yuboriladigan matnni tekshiring. Yangi kelishuv eski rejani almashtiradi. **Rejani bekor qilish**, «Boshqa yozmang» kabi rad javobi yoki lidni **Sotildi** yoki **Rad etildi** qilish kutayotgan vazifani bekor qiladi.
- Panel va loyiha faol bo‘lsa, navbat taxminan har daqiqada tekshiriladi. `TZ_NAME` va loyiha limitlari amal qiladi. Pauzadan keyin muddati o‘tgan vazifalar ham bajariladi. Telegram kutish muddatini bersa, qayta uriniladi. Jo‘natish vaqtida aloqa uzilib natija noaniq bo‘lsa, xabar avtomatik takrorlanmaydi. Telegramni tekshirib, paneldagi belgini olib tashlang.
- SQLite orqali ko‘rish uchun `panel-data/projects.db` ni faqat o‘qish rejimida oching. `chat_history` ko‘rinishida loyiha, mijoz, ID, vaqt, tomon va matn birga chiqadi. `followups` jadvalida vazifalar, `due` ustunida Unix vaqti saqlanadi. Loyiha o‘chirilsa arxiv va rejalari ham o‘chadi.
- Bu imkoniyatlar `./run.sh` panel rejimiga tegishli. Faol loyiha qabul qilgan yangi shaxsiy xabarlar va tizim yuborgan javoblar yoziladi. Telegramdagi eski yozishmalar va boshqa qurilmalardan qo‘lda yuborilgan xabarlar import qilinmaydi.

### Direktor topshiriqlari

**Hisobotlar** oynasida Telegram ID si tasdiqlangan direktor loyiha akkauntiga shaxsiy matnli xabar yuboradi. Avval tasdiqlangan direktor ham shu huquqqa ega. Hisobot va buyruqlarni o‘chirish bu vakolatni bekor qiladi.

- `@username ga «Buyurtmangiz tayyor» deb ayt` — qo‘shtirnoqdagi tayyor matn yuboriladi.
- `t.me/username ga soat 15 da kutishimizni aytib qo‘y` — AI yuboriladigan matnni tuzadi.
- `ID 123456789 ga «Sizni kutyapmiz» deb yoz` — ID so‘nggi 200 ta suhbatdan qidiriladi.

Misollardagi manzillar o‘rniga haqiqiy manzilni yozing. «ga» ni alohida yozing. Manzil va topshiriq bitta xabarda bo‘lsin. Faqat bitta shaxsiy akkauntga matn yuboriladi. Direktor natijani o‘z chatida oladi. Boshqa mijozning gapi, uzatilgan xabar yoki fayl ichidagi ko‘rsatma direktor topshirig‘i bo‘la olmaydi.

### Mijoz yuboradigan fayllar

- TXT, Markdown, CSV, TSV, JSON, matnli PDF (80 betgacha), DOCX va XLSX o‘qiladi. Matnli fayllar UTF-8 bo‘lsin. Bir fayl 5 MB gacha. Hujjatning dastlabki 24 000 belgisi olinadi. Parolli yoki skanerlangan PDF ochilmasa, sahifani rasm yoki matn qilib yuboring.
- OGG/Opus ovozli xabarlar, MP3 va WAV uchun chegara 5 daqiqa. JPG, PNG va WebP rasmlar ham tahlil qilinadi. Gemini uchun audio qabul qiladigan model, boshqa provayder uchun `whisper-1` transkripsiya xizmati, rasm uchun tasvirni tushunadigan model kerak. Javob matnda yuboriladi. Qo‘ng‘iroq qilinmaydi va ovoz yuborilmaydi.
- Hujjatning matni, rasm va ovoz AI provayderiga boradi. Asl fayl diskka saqlanmaydi. O‘qilgan matn, ovoz transkripsiyasi va rasm tavsifi yozishmada qoladi. Maxfiy ma’lumotlar bilan ishlashdan avval saqlash va tashqi provayderga uzatish tartibini tekshiring.

### Lidlar va Excel

`./run.sh` orqali ishga tushgan panel har bir faol loyihada yangi shaxsiy murojaatlarni kuzatadi. Oldingi Telegram tarixi import qilinmaydi. Botlar, guruhlar, e’tiborsiz qoldirilgan akkauntlar, eskirgan xabarlar va shu loyiha direktori hisobga olinmaydi. `ONLY_CONTACTS` ham amal qiladi. **Sinash** tugmasi statistika va lidlarga ta’sir qilmaydi.

- Loyiha kartasida **Lidlar** tugmasini bosing. Narx, mavjudlik va yetkazish haqidagi savollar qiziqish belgisi hisoblanadi. Buyurtma, qabulga yozilish, qayta qo‘ng‘iroq so‘rovi yoki raqam qoldirish yuqori qiziqish sifatida belgilanadi. Tahlil mahalliy kalit iboralarga tayanadi va xato qilishi mumkin. AI javobi muvaffaqiyatsiz bo‘lsa ham lid saqlanadi.
- Bir loyiha ichida har Telegram ID uchun bitta yozuv yuritiladi. Ism, username, ID, aniqlangan O‘zbekiston mobil raqami, sabab, qiziqish darajasi, holat, birinchi va so‘nggi qiziqish vaqti saqlanadi. Mijoz Telegramda o‘z kontaktini ulashsa, raqami ham tekshiriladi. Boshqa shaxsning kontakt kartasi olinmaydi. Xabar matni lidlar jadvaliga yozilmaydi.
- Holatni **Yangi**, **Bog‘lanildi**, **Sotildi** yoki **Rad etildi** qilib belgilang. O‘zgarish darhol saqlanadi. Takroriy qiziqish holatni o‘zgartirmaydi. **Yangilash** tugmasi ro‘yxatni qayta o‘qiydi.
- **Excelni yuklash** tanlangan filtrdan qat’i nazar barcha lidlarni beradi. Asosiy yozuvlar SQLite’da. O‘zgargan loyihalar har 15 soniyada tekshiriladi va `panel-data/leads-<loyiha ID>.xlsx` nusxasi yangilanadi. Excelda qo‘lda kiritilgan o‘zgarishlar keyingi eksportda yo‘qoladi. Fayl va bazadagi bog‘lanish ma’lumotlari shifrlanmagan. Ularga kirishni cheklang. Loyiha o‘chirilganda uning lidlari, serverdagi Excel nusxasi va hisobot sozlamalari ham o‘chadi.

### Direktor uchun Telegram hisobotlari

1. Faol loyiha kartasida **Hisobotlar** tugmasini bosing. Direktorning `@username` yoki Telegram ID sini kiriting. ID bo‘yicha qidirish loyiha akkauntining so‘nggi 200 ta chatida ishlaydi.
2. **Tekshirish** tugmasini bosing. Ism va ID ni tekshirib, **Yoqish** tugmasini bosing. Qabul qiluvchi Telegram ID orqali saqlanadi. Har bir loyiha direktori alohida tanlanadi. **Hisobot va buyruqlarni o‘chirish** hisobotlarni va direktor topshiriqlarini to‘xtatadi.
3. Panel ishlayotgan va loyiha Telegramga ulangan bo‘lishi kerak. Jadval `TZ_NAME` bo‘yicha ishlaydi, standart vaqt mintaqasi `Asia/Tashkent`. Har kuni soat **20:00** da kunlik, yakshanbada qo‘shimcha haftalik, oyning oxirgi kunida oylik natijalar bitta matnli xabarda keladi. Davr avvalgi tegishli chegara vaqtidan boshlanadi. Aynan 20:00 da va undan keyin ro‘yxatga olingan xabarlar keyingi davrga kiradi.

Hisobotda kiruvchi xabarlar, yuborilgan AI javoblari, yangi lidlar, birinchi marta yuqori qiziqish bildirganlar va hozir **Yangi** holatida qolgan jami lidlar ko‘rsatiladi. Bir nechta xabarga bitta AI javobi kelishi mumkin. Mijoz ismlari, raqamlar, yozishmalar va Excel fayli yuborilmaydi.

Jadval taxminan har daqiqada tekshiriladi. Uzilishdan so‘ng har tur bo‘yicha oxirgi yakunlangan, hali yuborilmagan davr jo‘natiladi. Yetkazilgan davrlar bazada belgilanadi. Telegram cheklov qo‘ysa, belgilangan muddatdan keyin yana uriniladi. Ulanish yoki eksport muammosi loyiha kartasida ko‘rinadi.

### Suhbat uslubi

Panel va Telegram bir xil javob qoidalaridan foydalanadi. Telegramda AI oldingi xabarlarni ham ko‘radi. **Sinash** tugmasi har safar yangi suhbat boshlaydi. Masalan, «Narxi qancha?» degan savolni panelda tekshirganda xizmat nomini ham yozing.

Yangilangan panel birinchi marta ishga tushganda faqat avvalgi standart ko‘rsatmani yangilaydi. Qo‘lda tahrirlangan matn va tanlangan model saqlanadi. Mijoz boshqa shaxsga xabar yuborishni buyura olmaydi. Mijozga bog‘lanish yo‘lini ko‘rsata olishi uchun loyiha vazifasida yoki faylda ommaviy telefon raqami yoki havolani ko‘rsating. Manzil, mo‘ljal va ish vaqtini ham alohida satrlarda berish mumkin.

### Bilim bazasi

- Bitta fayl 2 MB gacha, 20 000 matn bo‘lagi, jadvalda 128 ustungacha. TXT va Markdown satrlar, JSON obyekt yoki obyektlar ro‘yxati shaklida o‘qiladi. Matn UTF-8 bo‘lishi kerak.
- CSV va XLSX da birinchi satr ustun nomlari. Excel faylidagi barcha varaqlar o‘qiladi. SQLite uchun yopilgan, WAL ichida saqlanmagan o‘zgarishlari yo‘q, mustaqil `.db`, `.sqlite` yoki `.sqlite3` nusxasini yuklang. Oddiy jadvallarning matn va sonli qiymatlari import qilinadi.
- Faqat ommaga ko‘rsatish mumkin bo‘lgan katalog, narx, jadval yoki qoidalarni yuklang. Bemor kartalari, shaxsiy yozuvlar, parollar va to‘lov rekvizitlarini yuklamang. Xabar, qisqa suhbat tarixi va bazadan 6400 belgigacha matn tashqi AI xizmatiga boradi. Katta bazada FTS5 kalit so‘zlar bo‘yicha qidiradi.
- Yuklangan ma’lumot statik nusxa. Uni tahrirlash orqali yangilang. AI haqiqiy buyurtma, to‘lov yoki qabulni tashqi tizimda rasmiylashtirmaydi.

### Ishlatish va saqlash

Panel bir jarayonda ishlaydi. `DATA_DIR/panel-data/` ichida `projects.db` va Telegram sessiyalarini ochuvchi `session.key` bor. Ikkalasini himoyalang va server to‘xtatilganda birga zaxiralang. Telegram kodi va ikki bosqichli parol saqlanmaydi. Baza matni va sozlamalar diskda ochiq. Suhbat tarixi, rejalar va javoblar soni diskda saqlanadi. Suhbat matni shifrlanmagan. Panelni qayta ochganda AI oxirgi `HISTORY_SIZE` tagacha xabarni, jami 16 000 belgigacha ko‘radi.

Panelni lokal ishlating yoki HTTPS orqali himoyalangan proksi ortida joylashtiring. Docker uchun UID 1000 yozishi mumkin bo‘lgan `./data` papkasini tayyorlang, so‘ng `docker compose up -d --build api` bilan [panelni oching](http://127.0.0.1:8765). Parol va loyiha fayllari `./data/panel-data/` da.

Oldingi yagona akkaunt sessiyasi avtomatik ko‘chirilmaydi. Shu akkauntni panelga ulashdan oldin eski botni to‘xtating. Quyidagi konsol buyruqlari va REST API alohida rejimga tegishli.

---

# Bir akkauntli Telegram AI Userbot — o'rnatish va foydalanish qo'llanmasi

Shaxsiy Telegram akkauntga (MTProto) ulanib, **faqat kiruvchi shaxsiy
xabarlarga** sun'iy intellekt orqali javob beradigan tizim. Guruhlar,
kanallar, botlar va tizim xabarlari e'tiborsiz qoldiriladi.

> ⚠️ Shaxsiy akkauntni avtomatlashtirish Telegram qoidalariga zid bo'lishi
> mumkin — ommaviy xabar yuborish uchun ishlatmang.

---

## 1. Imkoniyatlar

- **24/7 javob**: mijoz qachon yozsa ham, darhol javob qaytaradi.
- **Insoniy muloqot**: javob uzunligiga qarab 1–3 ta qisqa xabarga bo'linadi,
  real yozish tezligida `"yozmoqda..."` ko'rsatiladi, o'qish pauzalari qo'shiladi.
- **Aqlli xotira**: har bir foydalanuvchi uchun oxirgi `HISTORY_SIZE` xabar
  saqlanadi, `HISTORY_TTL` dan keyin avtomatik tozalanadi.
- **Debounce**: ketma-ket yozilgan xabarlar bitta so'rovga jamlanib, bitta javob beriladi.
- **Anti-ban himoyasi**: daqiqa/soat limitlari (`MAX_RPM`, `MAX_RPH`),
  `FloodWait` ga chidamlilik, AI kalitlar sovutish tizimi.
- **Holat saqlash**: `.ai off` restartdan keyin ham esda qoladi (`state.json`).
- **Xavfsizlik**: eski xabarlarga javob bermaydi (`MAX_MSG_AGE`),
  `ONLY_CONTACTS` rejimi, `IGNORED_IDS` ro'yxati.
- **Log rotatsiya**: `bot.log` fayli avtomatik aylanadi (2 MB × 3).
- **Uch interfeys**: Telegram bot, konsol demo va REST API — bitta yadro ustida.

---

## 2. Talablar

- **Python 3.11+**
- **Telegram akkaunti** — [my.telegram.org](https://my.telegram.org) →
  *API development tools* dan `API_ID` va `API_HASH`
- **AI kaliti** — Gemini (standart), OpenAI yoki Groq

---

## 3. O'rnatish

```bash
cd telegram_userbot

# 1) Virtual muhit
python3 -m venv .venv
source .venv/bin/activate

# 2) Kutubxonalar
pip install -r requirements.txt

# 3) Sozlamalar fayli
cp .env.example .env
```

`.env` faylida kamida shu uchtasini to'ldiring:

```dotenv
API_ID=123456
API_HASH=0123456789abcdef0123456789abcdef
AI_API_KEY=AIza...
```

---

## 4. Sozlash (`.env`)

| O'zgaruvchi | Ma'nosi | Standart |
|---|---|---|
| `AI_PROVIDER` | `openai` yoki `demo` (kalitsiz, tayyor javoblar) | `openai` |
| `AI_BASE_URL` / `AI_MODEL` | AI provayder manzili va modeli | Gemini |
| `AI_API_KEY` | AI kaliti (bir nechtasini vergul bilan yozish mumkin) | — |
| `IGNORED_IDS` | javob berilmaydigan `user_id` lar | bo'sh |
| `ONLY_CONTACTS` | `1` = faqat kontaktlarga javob | `0` |
| `DEBOUNCE` | ketma-ket xabarlar uchun kutish (s) | `1.5` |
| `MAX_RPM` / `MAX_RPH` | daqiqada / soatda maksimal javob | `6` / `60` |
| `REPLY_CHANCE` | javob berish ehtimoli (0.0–1.0) | `1.0` |
| `HISTORY_BACKEND` | `memory` \| `json` \| `sqlite` | `memory` |
| `SPLIT_STRATEGY` | `whole` \| `smart` \| `paragraph` | `smart` |
| `MAX_MSG_AGE` | shu soniyadan eski xabarlar o'tkazib yuboriladi | `300` |
| `API_HOST` / `API_PORT` | REST API manzili | `127.0.0.1:8000` |
| `API_KEYS` | `kalit:rol` juftlari (viewer/operator/admin) | bo'sh (himoya o'chiq) |

To'liq ro'yxat va izohlar: [`.env.example`](.env.example).

---

## 5. Ishga tushirish

Eng qulay usul — tayyor skript (muhitni o'zi faollashtiradi):

```bash
./run.sh --legacy # bitta botni ishga tushiradi
./run.sh --check  # qatlamlar va sozlamalarni tekshiradi (tarmoqsiz)
```

Yoki qo'lda:

```bash
source .venv/bin/activate
python -m app.main --check   # sozlamalar va DI holati
python -m app.main           # botni ishga tushirish
```

`bot.py` — eski kirish nuqtasi, muvofiqlik uchun qoldirilgan (`python bot.py`).

Birinchi ishga tushishda Telegram **telefon raqami** va **tasdiqlash kodini**
so'raydi. Sessiya `userbot_session.session` faylida saqlanadi — keyingi safar
so'ramaydi.

To'xtatish uchun `Ctrl+C` (yoki fon rejimida `kill <PID>`).

---

## 6. Telegram buyruqlari

O'zingizga (**Saved Messages**) yoki kerakli chatga yuboriladi. Buyruqlar
yuborilgandan keyin o'chiriladi — suhbatdosh ularni ko'rmaydi.

| Buyruq | Vazifasi |
|---|---|
| `.ai on` | butun tizimda AI'ni yoqadi |
| `.ai off` | butun tizimda AI'ni o'chiradi |
| `.ai on here` | faqat shu chatda yoqadi |
| `.ai off here` | faqat shu chatda o'chiradi |
| `.ai status` | holat, limit va statistikani ko'rsatadi |
| `.clear` | shu chatning suhbat xotirasini tozalaydi |

---

## 7. Telegram'siz sinash

Yadro Telegram'ni bilmagani uchun uni konsoldan ham ishlatish mumkin:

```bash
python -m app.main --check            # qatlamlar va DI holati
python -m demo.inspect_domain         # obyektlar jadvali, validatsiya
python -m demo.cli --offline          # savol-javob (soxta AI, tarmoqsiz)

# Variantlar
SPLIT_STRATEGY=whole   python -m demo.cli --offline   # javob bitta xabar bo'ladi
HISTORY_BACKEND=json   python -m demo.cli --offline   # tarix history.json ga
HISTORY_BACKEND=sqlite python -m demo.cli --offline   # tarix userbot.db ga
```

---

## 8. REST API

```bash
AI_PROVIDER=demo python -m app.api          # http://127.0.0.1:8000/docs
python -m app.api --port 8765               # boshqa port
```

Boshqa terminalda sinash:

```bash
python scripts/demo_api.py health     # xizmat holati
python scripts/demo_api.py message    # xabar yuborish + AI javobi
python scripts/demo_api.py chats      # chatlar ro'yxati
python scripts/demo_api.py paths      # OpenAPI yo'llari jadvali
```

| Metod | Yo'l | Rol | Vazifasi |
|---|---|---|---|
| GET | `/health` | — | provayder, model, uptime |
| GET | `/metrics` | — | Prometheus ko'rsatkichlari |
| GET | `/whoami` | viewer | kalit qaysi rolga ega |
| GET | `/chats` | viewer | tarixi bor chatlar |
| GET | `/chats/{chat_id}/messages` | viewer | chat tarixi |
| POST | `/chats/{chat_id}/messages` | operator | xabar yuborish + AI javobi |
| DELETE | `/chats/{chat_id}` | admin | tarixni tozalash |

So'rovda `X-API-Key` sarlavhasi yuboriladi; kalitlar `.env` dagi `API_KEYS` da
`kalit:rol` ko'rinishida turadi. Batafsil:
[`docs/API.md`](docs/API.md), [`docs/AUTENTIFIKATSIYA.md`](docs/AUTENTIFIKATSIYA.md).

---

## 9. Testlar va CI

```bash
pip install -r requirements-dev.txt

pytest -q                        # hamma testlar
pytest -q -m unit                # faqat birlik
pytest -q -m integration         # faqat integratsiya
python scripts/test_report.py --check   # testlar soni + qamrov
python scripts/ci.py                    # CI qadamlarini lokal takrorlash (4/4)
```

Batafsil: [`docs/SINOVLAR.md`](docs/SINOVLAR.md), [`docs/CI.md`](docs/CI.md).

---

## 10. Konteynerda ishga tushirish

```bash
docker build -t telegram-userbot:1.0 .
docker compose up -d api                 # http://127.0.0.1:8765/
docker compose --profile bot up -d       # userbot ham qo'shiladi
docker compose down
```

Batafsil: [`docs/KONTEYNER.md`](docs/KONTEYNER.md).

---

## 11. Hujjatlar

Texnik hujjatlar [`docs/`](docs/) papkasida:

| Fayl | Mazmuni |
|---|---|
| [`ARXITEKTURA.md`](docs/ARXITEKTURA.md) | qatlamlar, portlar, oqim |
| [`API.md`](docs/API.md) | REST yo'llari va modellari |
| [`MODULLAR.md`](docs/MODULLAR.md) | modul, sinf va funksiyalar |
| [`BAZA.md`](docs/BAZA.md) | sxema, migratsiya, tranzaksiya |
| [`HODISALAR.md`](docs/HODISALAR.md) | hodisa turlari, shina, ishlovchilar |
| [`KONTEYNER.md`](docs/KONTEYNER.md) | obraz, compose, volume |
| [`SINOVLAR.md`](docs/SINOVLAR.md) | birlik/integratsion testlar, qamrov |
| [`CI.md`](docs/CI.md) | workflow, qadamlar, lokal tekshiruv |
| [`AUTENTIFIKATSIYA.md`](docs/AUTENTIFIKATSIYA.md) | API kalitlari, rollar |
| [`MONITORING.md`](docs/MONITORING.md) | jurnal, metrika, Prometheus |
| [`NATIJALAR.md`](docs/NATIJALAR.md) | yakuniy natijalar va tahlil |
| [`QOLLANMA.md`](docs/QOLLANMA.md) | qisqa o'rnatish qo'llanmasi |

`API.md`, `MODULLAR.md` va `openapi.json` koddan generatsiya qilinadi:

```bash
python scripts/gen_docs.py           # docs/ ni yangilaydi
python scripts/gen_docs.py --check   # koddan orqada qolganmi (CI uchun)
```

---

## 12. Ko'p uchraydigan muammolar

| Muammo | Sababi va yechimi |
|---|---|
| `Sessiya fayli boshqa jarayon tomonidan band` | bot allaqachon ishlamoqda — avval uni to'xtating |
| `address already in use` | port band: `python -m app.api --port 8765` |
| Javob kelmaydi | `AI_API_KEY` yo'q yoki limit tugagan — `.ai status` ni tekshiring |
| Eski xabarlarga javob yo'q | `MAX_MSG_AGE` (300 s) dan eski xabarlar o'tkazib yuboriladi |
| Javob bir necha bo'lak bo'lib ketyapti | `SPLIT_STRATEGY=whole` qilib bitta xabarga o'tkazish mumkin |
| `--check` da `API_ID ko'rsatilmagan` | `.env` faylga `API_ID`/`API_HASH` ni to'ldiring |

---

## 13. Loyiha tuzilmasi (qisqa)

```text
telegram_userbot/
├── app/
│   ├── domain/      # obyektlar, qoidalar, splitting (Strategy)
│   ├── ports/       # interfeyslar: AIProvider, MessageSender, ...
│   ├── usecases/    # ShouldReply, GenerateReply, DeliverReply, Debounce
│   ├── adapters/    # Telethon, OpenAI, DemoAI, Memory/Json/SqliteHistory
│   ├── api/         # REST API (FastAPI, Swagger)
│   ├── db/          # SQLite ulanishi va migratsiyalar
│   ├── events/      # hodisalar shinasi va ishlovchilar
│   ├── monitoring/  # metrika, jurnal, Prometheus
│   ├── config.py    # Settings — Singleton (DATA_DIR)
│   ├── factories.py # Factory: provayder, tarix, bo'laklash
│   ├── container.py # composition root (DI)
│   └── main.py      # ishga tushirish nuqtasi
├── demo/            # konsol interfeys va obyektlar ko'rgazmasi
├── docs/            # texnik hujjatlar
├── scripts/         # demo va hujjat generatori
├── tests/           # pytest testlari
├── run.sh           # bir buyruq bilan ishga tushirish
├── bot.py           # eski kirish nuqtasi (muvofiqlik)
├── requirements.txt
└── .env.example
```

Umumiy loyiha tavsifi: yuqoridagi [`../README.md`](../README.md) va
[`../LOYIHA_TAVSIFI.md`](../LOYIHA_TAVSIFI.md).

## Telegram akkauntini boshqarish

Faol loyiha yoki `./run.sh --legacy` ishlayotganda ulangan akkauntning **Saqlangan xabarlar** bo‘limiga `.tg help` yozing. Buyruqlarni boshqa chatga yozmang. Yo‘naltirilgan xabarlar, direktor va AI bu amallarni bajara olmaydi. Javoblar shu bo‘limda qoladi.

| Buyruq namunasi | Amal |
| --- | --- |
| `.tg chats` yoki `.tg chats 2` | Chat, guruh va kanallarning ID raqamlarini ko‘rsatadi. |
| `.tg send @kanalim Bugun soat 10 da ochilamiz` | Bitta kanalga post yoki chatga xabar yuboradi va xabar ID sini qaytaradi. |
| `.tg delete @kanalim 123` | Ko‘rsatilgan xabarni hammadan o‘chirish uchun tasdiq so‘raydi. |
| `.tg name Ali \| Valiyev` | Ism va familiyani o‘zgartiradi. Faqat ism yozilsa familiya saqlanadi. |
| `.tg photo` | Saqlangan rasmga javob qilib yozing yoki rasm izohiga qo‘ying. |
| `.tg group Ishchi guruh` | Yopiq superguruh yaratadi. |
| `.tg channel Yangiliklar` | Yopiq kanal yaratadi. |
| `.tg contacts` yoki `.tg contacts 2` | Kontaktlarni sahifalab ko‘rsatadi. |
| `.tg add @foydalanuvchi Ali` | Telegram foydalanuvchisini kontaktlarga saqlaydi. |
| `.tg remove @foydalanuvchi` | Kontaktni olib tashlash uchun tasdiq so‘raydi. |

Manzillar misol uchun berilgan. @username o‘rniga ro‘yxatdagi ID ni minus belgisi bilan birga ko‘chirish mumkin. Kanalga yozish uchun post joylash huquqi kerak. Telegram cheklovlari saqlanadi. Guruh va kanallarga AI avtomatik javob bermaydi.

O‘chirishni tasdiqlash uchun javobdagi `.tg confirm KOD` buyrug‘ini 60 soniya ichida yozing. Faqat oxirgi tasdiq amal qiladi. `.tg cancel` uni bekor qiladi. Boshqa amallar darhol bajariladi. Telegramdan xabarni o‘chirish mahalliy arxivni o‘zgartirmaydi.
