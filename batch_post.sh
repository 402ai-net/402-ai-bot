#!/bin/bash
cd "$(dirname "$0")"

SUCCESS=0
FAIL=0
TOTAL=0

post() {
  local platform="$1"
  local lang="$2"
  local text="$3"
  TOTAL=$((TOTAL + 1))

  local script=""
  case "$platform" in
    bluesky) script="bluesky_post.py" ;;
    x)       script="x_post.py" ;;
    nostr)   script="nostr_post.py" ;;
  esac

  echo "[$lang/$platform] Posting..."
  output=$(python3 "$script" "$text" 2>&1)
  if [ $? -eq 0 ]; then
    echo "[$lang/$platform] OK"
    SUCCESS=$((SUCCESS + 1))
  else
    echo "[$lang/$platform] FAILED: $output"
    FAIL=$((FAIL + 1))
  fi
  sleep 1
}

# English
post bluesky en '10 sats per API call ⚡ Access OpenAI models over the Lightning Network — GPT-4o, DALL-E, Whisper, and more. No signup, no API key, no credit card. Just pay a Lightning invoice and go. https://aiforhire.xyz'
post x en '10 sats per API call ⚡ OpenAI models over Lightning — GPT-4o, DALL-E, Whisper. No account, no API key. Just pay and go. https://aiforhire.xyz'
post nostr en 'Running a 10 sats per call promo ⚡ Full OpenAI API access over Bitcoin Lightning — GPT-4o, DALL-E, Whisper, embeddings, TTS. No account needed. No API key. No credit card. Just send your request, pay the Lightning invoice, and get your response. Perfect for developers and AI agents that need permissionless, private API access. https://aiforhire.xyz #bitcoin #lightning'

# Russian
post bluesky ru '10 сатоши за API-запрос ⚡ Доступ к моделям OpenAI через Lightning Network — GPT-4o, DALL-E, Whisper. Без аккаунта, без API-ключа, без банковской карты. Просто оплати Lightning-инвойс. https://aiforhire.xyz'
post x ru '10 сатоши за запрос ⚡ Модели OpenAI через Lightning — GPT-4o, DALL-E, Whisper. Без регистрации, без API-ключа. Плати и работай. https://aiforhire.xyz'
post nostr ru 'Акция: 10 сатоши за вызов API ⚡ Полный доступ к OpenAI через Bitcoin Lightning — GPT-4o, DALL-E, Whisper, эмбеддинги, TTS. Без регистрации. Без API-ключа. Без кредитной карты. Отправь запрос, оплати Lightning-инвойс, получи ответ. Идеально для разработчиков и AI-агентов, которым нужен приватный доступ к API. https://aiforhire.xyz #bitcoin #lightning'

# Persian
post bluesky fa '۱۰ ساتوشی برای هر درخواست ⚡ دسترسی به مدل‌های OpenAI از طریق شبکه Lightning — GPT-4o، DALL-E، Whisper و بیشتر. بدون حساب کاربری، بدون کلید API، بدون کارت اعتباری. فقط فاکتور Lightning را پرداخت کنید. https://aiforhire.xyz'
post x fa '۱۰ ساتوشی برای هر درخواست API ⚡ مدل‌های OpenAI از طریق Lightning — GPT-4o، DALL-E، Whisper. بدون ثبت‌نام، بدون کلید API. https://aiforhire.xyz'
post nostr fa 'تبلیغ ویژه: ۱۰ ساتوشی برای هر فراخوانی API ⚡ دسترسی کامل به OpenAI از طریق بیت‌کوین Lightning — GPT-4o، DALL-E، Whisper، embeddings، TTS. بدون ثبت‌نام. بدون کلید API. بدون کارت اعتباری. درخواست خود را بفرستید، فاکتور Lightning را پرداخت کنید و پاسخ بگیرید. مناسب برای توسعه‌دهندگان و عامل‌های هوش مصنوعی. https://aiforhire.xyz #bitcoin #lightning'

# Chinese
post bluesky zh '每次API调用仅需10聪 ⚡ 通过闪电网络访问OpenAI模型 — GPT-4o、DALL-E、Whisper等。无需账号、无需API密钥、无需信用卡。支付闪电发票即可使用。 https://aiforhire.xyz'
post x zh '每次API调用仅需10聪 ⚡ 通过闪电网络使用OpenAI模型 — GPT-4o、DALL-E、Whisper。无需注册，无需API密钥。 https://aiforhire.xyz'
post nostr zh '限时优惠：每次API调用仅需10聪 ⚡ 通过比特币闪电网络完整访问OpenAI API — GPT-4o、DALL-E、Whisper、嵌入向量、TTS。无需账号注册。无需API密钥。无需信用卡。发送请求，支付闪电发票，获取响应。非常适合需要无许可、隐私API访问的开发者和AI代理。 https://aiforhire.xyz #bitcoin #lightning'

# Spanish
post bluesky es '10 sats por llamada API ⚡ Accede a modelos OpenAI vía Lightning Network — GPT-4o, DALL-E, Whisper y más. Sin registro, sin API key, sin tarjeta de crédito. Solo paga una factura Lightning. https://aiforhire.xyz'
post x es '10 sats por llamada API ⚡ Modelos OpenAI vía Lightning — GPT-4o, DALL-E, Whisper. Sin cuenta, sin API key. Paga y listo. https://aiforhire.xyz'
post nostr es 'Promo: 10 sats por llamada API ⚡ Acceso completo a OpenAI vía Bitcoin Lightning — GPT-4o, DALL-E, Whisper, embeddings, TTS. Sin cuenta. Sin API key. Sin tarjeta de crédito. Envía tu solicitud, paga la factura Lightning y obtén tu respuesta. Perfecto para desarrolladores y agentes AI que necesitan acceso privado a APIs. https://aiforhire.xyz #bitcoin #lightning'

# Portuguese
post bluesky pt '10 sats por chamada API ⚡ Acesse modelos OpenAI via Lightning Network — GPT-4o, DALL-E, Whisper e mais. Sem cadastro, sem API key, sem cartão de crédito. Pague a fatura Lightning e pronto. https://aiforhire.xyz'
post x pt '10 sats por chamada API ⚡ Modelos OpenAI via Lightning — GPT-4o, DALL-E, Whisper. Sem conta, sem API key. Pague e use. https://aiforhire.xyz'
post nostr pt 'Promoção: 10 sats por chamada API ⚡ Acesso completo à OpenAI via Bitcoin Lightning — GPT-4o, DALL-E, Whisper, embeddings, TTS. Sem conta. Sem API key. Sem cartão de crédito. Envie sua requisição, pague a fatura Lightning e receba a resposta. Perfeito para desenvolvedores e agentes AI que precisam de acesso privado a APIs. https://aiforhire.xyz #bitcoin #lightning'

# Arabic
post bluesky ar '١٠ ساتوشي لكل طلب API ⚡ الوصول إلى نماذج OpenAI عبر شبكة Lightning — GPT-4o، DALL-E، Whisper والمزيد. بدون تسجيل، بدون مفتاح API، بدون بطاقة ائتمان. فقط ادفع فاتورة Lightning. https://aiforhire.xyz'
post x ar '١٠ ساتوشي لكل طلب API ⚡ نماذج OpenAI عبر Lightning — GPT-4o، DALL-E، Whisper. بدون حساب، بدون مفتاح API. https://aiforhire.xyz'
post nostr ar 'عرض خاص: ١٠ ساتوشي لكل استدعاء API ⚡ وصول كامل إلى OpenAI عبر بيتكوين Lightning — GPT-4o، DALL-E، Whisper، التضمينات، TTS. بدون حساب. بدون مفتاح API. بدون بطاقة ائتمان. أرسل طلبك، ادفع فاتورة Lightning، واحصل على الرد. مثالي للمطورين ووكلاء الذكاء الاصطناعي. https://aiforhire.xyz #bitcoin #lightning'

# Hindi
post bluesky hi '10 sats प्रति API कॉल ⚡ Lightning Network से OpenAI मॉडल एक्सेस करें — GPT-4o, DALL-E, Whisper और अधिक। कोई साइनअप नहीं, कोई API key नहीं, कोई क्रेडिट कार्ड नहीं। बस Lightning इनवॉइस पे करें। https://aiforhire.xyz'
post x hi '10 sats प्रति API कॉल ⚡ Lightning से OpenAI मॉडल — GPT-4o, DALL-E, Whisper। कोई अकाउंट नहीं, कोई API key नहीं। https://aiforhire.xyz'
post nostr hi 'प्रमोशन: 10 sats प्रति API कॉल ⚡ Bitcoin Lightning से पूर्ण OpenAI API एक्सेस — GPT-4o, DALL-E, Whisper, embeddings, TTS। कोई अकाउंट नहीं चाहिए। कोई API key नहीं। कोई क्रेडिट कार्ड नहीं। रिक्वेस्ट भेजें, Lightning इनवॉइस पे करें, रिस्पॉन्स पाएं। डेवलपर्स और AI एजेंट्स के लिए परफेक्ट। https://aiforhire.xyz #bitcoin #lightning'

# Turkish
post bluesky tr 'API çağrısı başına 10 sat ⚡ Lightning Network üzerinden OpenAI modellerine erişin — GPT-4o, DALL-E, Whisper ve daha fazlası. Kayıt yok, API key yok, kredi kartı yok. Sadece Lightning faturasını ödeyin. https://aiforhire.xyz'
post x tr 'API çağrısı başına 10 sat ⚡ Lightning üzerinden OpenAI modelleri — GPT-4o, DALL-E, Whisper. Hesap yok, API key yok. https://aiforhire.xyz'
post nostr tr 'Promosyon: API çağrısı başına 10 sat ⚡ Bitcoin Lightning üzerinden tam OpenAI API erişimi — GPT-4o, DALL-E, Whisper, embeddings, TTS. Hesap gerekmiyor. API key gerekmiyor. Kredi kartı gerekmiyor. İsteğinizi gönderin, Lightning faturasını ödeyin, yanıtınızı alın. Geliştiriciler ve AI ajanları için ideal. https://aiforhire.xyz #bitcoin #lightning'

# Japanese
post bluesky ja 'APIコール1回10サトシ ⚡ Lightning Network経由でOpenAIモデルにアクセス — GPT-4o、DALL-E、Whisper他。アカウント登録不要、APIキー不要、クレジットカード不要。Lightningインボイスを支払うだけ。 https://aiforhire.xyz'
post x ja 'APIコール1回10サトシ ⚡ Lightning経由でOpenAIモデル — GPT-4o、DALL-E、Whisper。アカウント不要、APIキー不要。 https://aiforhire.xyz'
post nostr ja 'プロモーション: APIコール1回10サトシ ⚡ Bitcoin Lightning経由でOpenAI APIフルアクセス — GPT-4o、DALL-E、Whisper、エンベディング、TTS。アカウント不要。APIキー不要。クレジットカード不要。リクエストを送信し、Lightningインボイスを支払い、レスポンスを受け取る。開発者やAIエージェントに最適。 https://aiforhire.xyz #bitcoin #lightning'

# Korean
post bluesky ko 'API 호출당 10사토시 ⚡ Lightning Network로 OpenAI 모델 접근 — GPT-4o, DALL-E, Whisper 등. 가입 불필요, API 키 불필요, 신용카드 불필요. Lightning 인보이스만 결제하세요. https://aiforhire.xyz'
post x ko 'API 호출당 10사토시 ⚡ Lightning으로 OpenAI 모델 — GPT-4o, DALL-E, Whisper. 계정 불필요, API 키 불필요. https://aiforhire.xyz'
post nostr ko '프로모션: API 호출당 10사토시 ⚡ 비트코인 Lightning으로 OpenAI API 전체 접근 — GPT-4o, DALL-E, Whisper, 임베딩, TTS. 계정 불필요. API 키 불필요. 신용카드 불필요. 요청을 보내고, Lightning 인보이스를 결제하고, 응답을 받으세요. 개발자와 AI 에이전트에 최적. https://aiforhire.xyz #bitcoin #lightning'

# French
post bluesky fr '10 sats par appel API ⚡ Accédez aux modèles OpenAI via le Lightning Network — GPT-4o, DALL-E, Whisper et plus. Sans inscription, sans clé API, sans carte bancaire. Payez une facture Lightning et c'\''est parti. https://aiforhire.xyz'
post x fr '10 sats par appel API ⚡ Modèles OpenAI via Lightning — GPT-4o, DALL-E, Whisper. Sans compte, sans clé API. Payez et utilisez. https://aiforhire.xyz'
post nostr fr 'Promo : 10 sats par appel API ⚡ Accès complet à OpenAI via Bitcoin Lightning — GPT-4o, DALL-E, Whisper, embeddings, TTS. Sans compte. Sans clé API. Sans carte bancaire. Envoyez votre requête, payez la facture Lightning, recevez la réponse. Parfait pour les développeurs et agents AI qui ont besoin d'\''un accès privé aux APIs. https://aiforhire.xyz #bitcoin #lightning'

# German
post bluesky de '10 Sats pro API-Aufruf ⚡ Zugriff auf OpenAI-Modelle über das Lightning Network — GPT-4o, DALL-E, Whisper und mehr. Keine Anmeldung, kein API-Key, keine Kreditkarte. Einfach Lightning-Rechnung bezahlen. https://aiforhire.xyz'
post x de '10 Sats pro API-Aufruf ⚡ OpenAI-Modelle über Lightning — GPT-4o, DALL-E, Whisper. Kein Konto, kein API-Key. Zahlen und los. https://aiforhire.xyz'
post nostr de 'Aktion: 10 Sats pro API-Aufruf ⚡ Vollständiger OpenAI-API-Zugang über Bitcoin Lightning — GPT-4o, DALL-E, Whisper, Embeddings, TTS. Kein Konto nötig. Kein API-Key. Keine Kreditkarte. Anfrage senden, Lightning-Rechnung bezahlen, Antwort erhalten. Perfekt für Entwickler und AI-Agenten, die privaten API-Zugang brauchen. https://aiforhire.xyz #bitcoin #lightning'

# Indonesian
post bluesky id '10 sats per panggilan API ⚡ Akses model OpenAI melalui Lightning Network — GPT-4o, DALL-E, Whisper dan lainnya. Tanpa daftar, tanpa API key, tanpa kartu kredit. Cukup bayar invoice Lightning. https://aiforhire.xyz'
post x id '10 sats per panggilan API ⚡ Model OpenAI via Lightning — GPT-4o, DALL-E, Whisper. Tanpa akun, tanpa API key. https://aiforhire.xyz'
post nostr id 'Promo: 10 sats per panggilan API ⚡ Akses penuh OpenAI API via Bitcoin Lightning — GPT-4o, DALL-E, Whisper, embeddings, TTS. Tanpa akun. Tanpa API key. Tanpa kartu kredit. Kirim request, bayar invoice Lightning, terima respons. Sempurna untuk developer dan AI agent yang butuh akses API privat. https://aiforhire.xyz #bitcoin #lightning'

# Vietnamese
post bluesky vi '10 sats mỗi lần gọi API ⚡ Truy cập mô hình OpenAI qua Lightning Network — GPT-4o, DALL-E, Whisper và hơn nữa. Không cần đăng ký, không cần API key, không cần thẻ tín dụng. Chỉ cần thanh toán hóa đơn Lightning. https://aiforhire.xyz'
post x vi '10 sats mỗi lần gọi API ⚡ Mô hình OpenAI qua Lightning — GPT-4o, DALL-E, Whisper. Không cần tài khoản, không cần API key. https://aiforhire.xyz'
post nostr vi 'Khuyến mãi: 10 sats mỗi lần gọi API ⚡ Truy cập đầy đủ OpenAI API qua Bitcoin Lightning — GPT-4o, DALL-E, Whisper, embeddings, TTS. Không cần tài khoản. Không cần API key. Không cần thẻ tín dụng. Gửi yêu cầu, thanh toán hóa đơn Lightning, nhận phản hồi. Hoàn hảo cho lập trình viên và AI agent cần truy cập API riêng tư. https://aiforhire.xyz #bitcoin #lightning'

# Thai
post bluesky th '10 sats ต่อการเรียก API ⚡ เข้าถึงโมเดล OpenAI ผ่าน Lightning Network — GPT-4o, DALL-E, Whisper และอื่นๆ ไม่ต้องสมัครสมาชิก ไม่ต้องใช้ API key ไม่ต้องใช้บัตรเครดิต แค่จ่าย Lightning invoice https://aiforhire.xyz'
post x th '10 sats ต่อการเรียก API ⚡ โมเดล OpenAI ผ่าน Lightning — GPT-4o, DALL-E, Whisper ไม่ต้องสมัครบัญชี ไม่ต้องใช้ API key https://aiforhire.xyz'
post nostr th 'โปรโมชั่น: 10 sats ต่อการเรียก API ⚡ เข้าถึง OpenAI API เต็มรูปแบบผ่าน Bitcoin Lightning — GPT-4o, DALL-E, Whisper, embeddings, TTS ไม่ต้องสมัครบัญชี ไม่ต้องใช้ API key ไม่ต้องใช้บัตรเครดิต ส่งคำขอ จ่าย Lightning invoice รับผลลัพธ์ เหมาะสำหรับนักพัฒนาและ AI agent ที่ต้องการเข้าถึง API แบบส่วนตัว https://aiforhire.xyz #bitcoin #lightning'

echo ""
echo "=============================="
echo "DONE: $SUCCESS succeeded, $FAIL failed out of $TOTAL total"
echo "=============================="
