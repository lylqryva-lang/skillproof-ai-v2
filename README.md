# SkillProof AI

CV-dəki iddiaları real bacarıq sübutuna çevirən HR platforması:
**Vakansiya → AI ilə CV analizi → kamera monitorinqli test → HR qərarı → müsahibə.**

## Quraşdırma

```bash
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
# .env faylında GEMINI_API_KEY və SMTP ayarlarını doldurun
streamlit run app.py
```

Köhnə `skillproof.db` faylınızı eyni qovluğa qoysanız, proqram ilk açılışda yeni sütun və cədvəlləri özü əlavə edir. Bu zaman məlumatlar silinmir.

## Təqdimat üçün demo

Paketdə uydurma məlumatlarla hazır baza var: `skillproof_demo.db` və `uploads/demo_cv_*.pdf`. Real bazanıza toxunmur.

1. `.env` faylında `DB_PATH=skillproof_demo.db` yazın.
2. `streamlit run app.py`

Hər demo hesabın öz təsadüfi şifrəsi var. Hesablar və şifrələr yalnız sizin kompüterinizdəki `demo_logins.txt` faylındadır. Bu fayl GitHub-a yüklənmir, onu heç kimlə paylaşmayın.

Demoda göstərilə bilən hallar:
- **Nigar** — 9/10 düzgün, 1 dəfə kənara baxıb və 1 dəfə danışıb. Etibarlılıq 89%, yekun bal 80%: HR qərarını gözləyir.
- **Kamran** — 8/10 düzgün, amma kamera hadisələri çoxdur. Etibarlılıq 65%, yekun bal 52%: keçmir. Kameranın nəticəyə təsirini göstərmək üçündür.
- **Aysu** — test zamanı başqa vərəqə keçib, testdən kənarlaşdırılıb.
- **Leyla** — müsahibəyə dəvət olunub.
- **Murad** — testi hələ yazmayıb, testi canlı göstərmək üçündür.
- **Elvin** — CV uyğunluğu 42%-dir, ona görə test göndərilmir.
- **Komanda** bölməsində Rauf-un qoşulma sorğusu təsdiq gözləyir.

Demo bazanı sıfırdan yaratmaq üçün: `python seed_demo.py --path skillproof_demo.db`. Bu əmr bütün şifrələri yeniləyir və onları `demo_logins.txt`-ə yazır.

## Test qaydaları (TestGorilla tipli monitorinq)

- Test linki yalnız namizədin öz hesabı ilə açılır. Test bir dəfə yazılır, müddəti `TEST_DURATION_MINUTES` qədərdir.
- **Səhifəni tərk etmək** (başqa vərəqə və ya proqrama keçmək, pəncərəni kiçiltmək), **səhifəni yeniləmək və ya bağlamaq** namizədi dərhal testdən kənarlaşdırır.
- Kamera vasitəsilə **kənara baxma, danışıq, üzün görünməməsi və birdən çox şəxs** aşkarlanır. Hər hadisə etibarlılıq balından bal çıxır və hadisə anında kameradan şəkil saxlanılır.
- **Yekun bal = düzgün cavab faizi × etibarlılıq.** Testdən keçmək üçün yekun bal ≥ 70% və etibarlılıq ≥ 50% olmalıdır.
- Namizəd nəticəsini görmür. Ona bu mesaj göstərilir: *"Nəticələriniz və CV-niz peşəkar HR mütəxəssislərimizə göndərildi. Sizə geri dönüş ediləcək."*
- Testdən keçən namizəd avtomatik dəvət almır. Qərarı HR verir: tarix, saat və yer seçib dəvət göndərir və ya namizədi rədd edir.

### Kamera ilə bağlı vacib qeydlər
- Kamera yalnız **https** ünvanda və ya `localhost`-da işləyir. Bu brauzerin tələbidir.
- AI modeli (`face_landmarker.task`, ~3.6 MB) ilk açılışda Google serverindən yüklənir. İnternetdən asılı olmamaq üçün faylı bir dəfə endirib `proctoring/` qovluğuna qoyun, proqram onu avtomatik tapacaq:
  https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
- Kənara baxma və danışıq heuristik üsullarla aşkarlanır. Səhv xəbərdarlıq ola bilər, ona görə hər hadisənin şəkli HR üçün saxlanılır. Yekun qərarı insan verir.

## Təhlükəsizlik

- 5 uğursuz girişdən sonra hesab 15 dəqiqəlik bloklanır.
- Şifrə e-mailə göndərilən 6 rəqəmli kodla bərpa olunur. Kod 15 dəqiqə etibarlıdır, saatda ən çox 3 kod istənə bilər.
- Səhifə yeniləndikdə və ya 30 dəqiqə hərəkətsizlikdən sonra istifadəçi hesabdan çıxır.
- Mövcud şirkətə qoşulan HR şirkətin HR-ı təsdiqləyənə qədər daxil ola bilmir.
- Namizəddən şəxsi məlumatların emalına razılıq alınır.

## Serverə yerləşdirmə (localhost problemi)

`localhost` ünvanı yalnız sizin kompüterinizdə açılır. Namizədlər test linkini öz telefon və ya kompüterlərində aça bilsinlər deyə sayt internetdə olmalıdır. Kamera da yalnız **https** ünvanda işləyir. Test linkləri avtomatik olaraq saytın açıldığı ünvanla yaradılır, ona görə `APP_BASE_URL`-i ayrıca yazmağa ehtiyac yoxdur.

### Variant A — Streamlit Community Cloud (pulsuz, daimi https link)
1. https://github.com-da yeni **private** repo yaradın (məs. `skillproof-ai`).
2. Layihəni GitHub-a yükləyin. Ən asan yol GitHub Desktop-dur: *File → Add local repository →* `Desktop\SkillProof-AI` *→ Publish repository*. `.env`, `venv` və real `skillproof.db` `.gitignore` sayəsində yüklənmir.
3. https://share.streamlit.io saytına GitHub hesabı ilə daxil olun və **Create app** seçin: repo, branch `main`, fayl `app.py`.
4. **Advanced settings → Secrets** bölməsinə `.env` faylınızdakı dəyərləri bu formatda yazın:
   ```toml
   GEMINI_API_KEY = "..."
   SMTP_EMAIL = "..."
   SMTP_APP_PASSWORD = "..."
   DB_PATH = "skillproof_demo.db"
   ```
5. **Deploy** basın. Bir neçə dəqiqəyə `https://...streamlit.app` linki hazır olur.

Qeyd: Streamlit Cloud-da disk müvəqqətidir. Server yenidən başlayanda sonradan əlavə olunan məlumatlar itə bilər. Təqdimat üçün bu problem deyil, çünki demo baza repoda saxlanılır. Real istifadə üçün daimi diski olan server (Render + Persistent Disk, VPS) seçin və `DB_PATH`-i həmin diskə yönləndirin.

### Variant B — Təqdimat günü üçün müvəqqəti link (Cloudflare Tunnel)
1. `cloudflared` proqramını yükləyin: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
2. Saytı adi qaydada işə salın (`streamlit run app.py`).
3. İkinci terminalda: `cloudflared tunnel --url http://localhost:8501`
4. Terminalda çıxan `https://....trycloudflare.com` linkini brauzerdə açın və HR kimi oradan işləyin. Test linkləri də bu ünvanla gedəcək.

Kompüter və hər iki terminal açıq qaldıqca link işləyir. Hər dəfə işə salanda link dəyişir.
