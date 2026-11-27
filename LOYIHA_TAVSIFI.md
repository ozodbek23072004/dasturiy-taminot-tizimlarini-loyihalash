# Telegram AI Userbot — Loyiha tavsifi va taqdimot matni

## 1. Qisqa taqdimot (Pitch)

**Telegram AI Userbot — 24/7 ishlaydigan aqlli virtual admin**

Ushbu loyiha tashkilotlar, onlayn do'kon egalari va tadbirkorlar uchun shaxsiy Telegram akkauntida **doimiy admin va maslahatchi** vazifasini bajaruvchi sun'iy intellekt tizimidir.

Odatda mijozlar kechasi, dam olish kunlari yoki ish vaqtidan tashqarida yozganda javob kechikishi sababli buyurtmalar yo'qotiladi. Bu tizim esa sutkaning **istalgan vaqtida (24/7)** mijozlarning shaxsiy xabarlariga tezkor, tushunarli va xushmuomalalik bilan javob qaytaradi.

Eng muhimi — tizim oddiy shablonli bot emas, balki bevosita **egasi nomidan** insondek jonli muloqot qiladi: suhbat tarixini eslab qoladi, "yozmoqda..." holatini ko'rsatadi va mijoz bir nechta xabarni bo'lib-bo'lib yozsa ham, barchasini jamlab bitta aniq javob beradi.

---

## 2. Batafsil tushuntirish (Hisobot va hujjatlar uchun)

### Loyiha qaysi muammoni hal qiladi?
Onlayn do'konlar, xizmat ko'rsatish markazlari va tashkilotlarga Telegram orqali kuniga ko'plab bir xil yoki shoshilinch savollar kelib tushadi. Har bir mijozga o'z vaqtida javob berish uchun alohida operator yollash yoki doim telefonga qarab o'tirish katta vaqt va mablag' talab qiladi. **Telegram AI Userbot** ushbu jarayonni avtomatlashtirib, mijozlar bilan birinchi bosqichdagi muloqotni to'liq o'z zimmasiga oladi.

### Asosiy afzalliklari va imkoniyatlari
- **24/7 uzluksiz ishlash:** Ish vaqtidan tashqari, tunda yoki bayram kunlarida ham mijozlarni kutdirmasdan darhol javob beradi.
- **Tashkilot va do'konga moslashuvchanlik:** `telegram_userbot/bot.py` faylidagi tizim ko'rsatmasini (`SYSTEM_PROMPT`) o'zgartirish orqali uni istalgan soha — onlayn do'kon, o'quv markazi, yetkazib berish xizmati yoki texnik qo'llab-quvvatlash adminiga aylantirish mumkin.
- **Kontekstni tushunish (xotira):** Har bir mijoz bilan oxirgi 10 ta xabar tarixini xotirada saqlaydi, shuning uchun suhbat uzilib qolmaydi va mantiqiy davom etadi.
- **Jonli insondek muloqot:**
  - Ketma-ket kelgan xabarlarni kutib turib (`DEBOUNCE`), bitta yaxlit javob yuboradi.
  - Javob yuborishdan oldin `"typing..."` ("yozmoqda...") holatini ko'rsatadi va javob uzunligiga mos tabiiy kechikishni qo'llaydi.
  - Suhbatdosh qaysi tilda yozsa, o'sha tilda samimiy va tushunarli javob qaytaradi.
- **Xavfsiz va nazoratli boshqaruv:**
  - Faqat shaxsiy (DM) matnli xabarlarga javob beradi; guruhlar, kanallar, botlar, Telegram tizim xabarlari va `IGNORED_IDS` ro'yxatidagi kontaktlarga aralashmaydi.
  - Egasi istalgan chatda `.ai off here` buyrug'i bilan sun'iy intellektni vaqtincha o'chirib, suhbatni o'zi davom ettirishi, `.ai on` / `.ai off` orqali butun tizimni yoqib-o'chirishi yoki `.clear` bilan suhbat xotirasini tozalashi mumkin (buyruqlar yuborilgandan so'ng o'chiriladi va suhbatdoshga ko'rinmaydi).
- **Barqaror ishlash:** Bir nechta AI API kalitlarini qo'llab-quvvatlaydi (biri ishlamay qolsa avtomatik keyingisiga o'tadi) hamda Telegram cheklovlariga (`FloodWaitError`) chidamli.

---

## 3. Og'zaki taqdimot (Himoya) uchun qisqa nutq

> *"Assalomu alaykum. Mening loyiham — **Telegram AI Userbot**. Bu tizim onlayn do'kon egalari va tashkilotlar uchun 24/7 rejimda ishlaydigan aqlli Telegram admin vazifasini bajaradi. Mijoz kechasi soat 2 da yozadimi yoki ish vaqtidami — farqi yo'q, tizim darhol javob beradi.*
>
> *Oddiy tugmali botlardan farqi shundaki, u Telethon orqali bevosita shaxsiy akkauntda ishlaydi va mijoz bilan xuddi haqiqiy menejerdek tabiiy suhbatlashadi: suhbat tarixini eslab qoladi, mijoz bo'lib-bo'lib yozgan xabarlarni bitta qilib tushunadi va kerak paytda egasi bitta buyruq bilan suhbatni o'z qo'liga olishi mumkin."*
