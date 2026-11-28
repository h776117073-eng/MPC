# حزمة الإنتاج الأولى: Farmyard Freeze Dance!

القناة التجريبية: Pip & Pals Playtime.

الفيديو عمودي 9:16 بدقة 1080×1920 وبمعدل 30 إطاراً في الثانية، ومدته قرابة 31 ثانية. يتكون من ثمانية مشاهد وتعليمات حركية إنجليزية: stomp like a cow, wiggle like a pig, waddle like a duck، ثم freeze.

## حدود النسخة
هذه نسخة مراجعة بصرية وليست تحريكاً كاملاً للشخصيات. الصور ثابتة مع حركة كاميرا بطيئة؛ الشخصيات لا تؤدي حركات جسم مستمرة. صوت eSpeak آلي ومؤقت ويجب استبداله بصوت طبيعي مرخّص قبل النشر. توجد اختلافات صغيرة بين صور المزرعة في تفاصيل الملابس والملامح، لذا ينبغي تثبيت نموذج الشخصية قبل إنتاج سلسلة طويلة.

لم يتم استدعاء Google AI Studio أو Runway أو Canva لتوليد الفيديو، ولم تُشغّل GitHub Actions ولم تُستهلك حصة Google. ملفات الدبلجة الأصلية في MPC لم تتغير.

## التشغيل محلياً
المتطلبات: Python 3.10+ وFFmpeg وeSpeak وخط Noto Sans Black وحزمتا Pillow وNumPy. توضع الصور التالية في مجلد assets بجوار السكربت: character_reference.png وfarm_poster_a.png وfarm_poster_b.png وfarm_poster_c.png.

    python -m pip install Pillow numpy
    python render_first_video.py

ينتج السكربت ملف MP4 وصورة غلاف وملف captions.srt وبيانات التصدير. الصور الثنائية الكبيرة لا تُرفع إلى هذا الفرع؛ تتوفر في حزمة المراجعة المحلية.