Real Income US - Telegram Mini App
===================================

Ki ki ache:
- index.html : Mini app-er page (Home, Ads, Tasks, Wallet, Profile - Bangla UI)
- server.py  : Backend (Python stdlib only, alada kichu install lagbe na)
- miniapp.db : SQLite database (server prothombar chalale nije toiri hobe)

Local-e chalano (test):
  cd ~/workspace/telegram-miniapp
  python3 server.py 8080
  Browser-e kholo: http://localhost:8080
  (Telegram-er baire demo user diye cholbe)

API:
- GET  /api/me?uid=123        -> balance, referral, ad stats
- GET  /api/tasks             -> kajer list
- POST /api/register          -> user register + referral bonus (20 taka, ekbar)
- POST /api/proof             -> kajer proof joma
- POST /api/ad-view           -> ad dekhar por 1 taka credit (daily limit shoho)
- POST /api/withdraw          -> withdraw request (min 300 taka + 10 referral lagbe)

Launch korte ja ja lagbe:
1. Notun bot: @BotFather-e /newbot diye bot banao (ba purono bot-i use koro).
2. HTTPS hosting: Telegram Mini App shudhu public HTTPS URL-e chole.
   Server-ta ekta VPS/hosting-e tule domain + SSL (Let's Encrypt) bosate hobe.
   Localhost diye Telegram-e khulbe na.
3. BotFather menu button: /mybots -> bot select -> Bot Settings ->
   Menu Button -> mini app-er HTTPS URL bosao. Tahole bot khullei
   niche menu button diye app khulbe.
4. Ad network zone ID: Monetag / Gigapub / Adsgram / Adsterra account
   khule zone ID niye index.html-er upore AD_CONFIG object-e bosao.
   Zone ID khali thakle demo countdown dekhabe (test mode).
5. Security (guruttopurno): public launch-er age server.py-te
   BOT_TOKEN environment variable diye initData signature validation
   chalu korte hobe (validate_init_data function-e TODO lekha ache).
   Na hole keu fake uid diye onner balance niye khelte parbe.
   Chalano: BOT_TOKEN=<token> python3 server.py 8080
   (Token kokhono code-e ba chat-e likhbe na.)

Settings bodlano (server.py upore):
- MIN_WITHDRAW = 300      (sorbonimno withdraw)
- MIN_REFERRALS = 10      (withdraw-er jonno referral shorto)
- REFERRAL_BONUS = 20     (proti referral-e bonus)
- AD_REWARD = 1.0         (proti ad view-te taka)
- AD_LIMITS               (proti network-e daily ad limit)

Admin kaj:
- Notun task add: miniapp.db-te tasks table-e row bosao
  (title, description, reward, link, active=1)
- Proof approve: submissions table-e status 'approved' kore
  user-er balance-e reward jog korte hobe (ekhon manual).
- Withdraw paid: withdraws table-e status 'paid' koro,
  taka bKash/Nagad/Binance-e nije pathate hobe.

Sotorko kotha:
- User-der payment tomar dayitto. Ad income-er cheye beshi
  protishruti dile nijer pocket theke dite hobe.
- Ad network incentivized traffic (taka diye ad dekhano)
  bujhle account bondho kore dite pare.
