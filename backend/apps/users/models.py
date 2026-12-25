from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.conf import settings
import random


class User(AbstractUser):
    phone = models.CharField(max_length=15, unique=True, db_index=True, verbose_name='شماره تلفن')
    national_id = models.CharField(max_length=10, null=True, blank=True, unique=True, db_index=True, verbose_name='کد ملی')
    
    USER_TYPES = [
        ('buyer', 'خریدار'),
        ('seller', 'فروشنده'),
        ('courier', 'پیک'),
        ('service_provider', 'سرویس‌دهنده'),
        ('hybrid', 'هیبرید'),
    ]
    user_type = models.CharField(max_length=20, choices=USER_TYPES, default='buyer', verbose_name='نوع کاربر')
    
    # نقش‌های چندگانه (buyer, seller, courier, service_provider)
    ROLE_KEYS = ['buyer', 'seller', 'courier', 'service_provider']
    roles = models.JSONField(default=list, blank=True, verbose_name='نقش‌ها')

    # ===== سیستم معرفی =====
    referral_code = models.CharField(
        max_length=10, blank=True, default='', db_index=True,
        verbose_name='کد معرف (کد ملی)'
    )
    is_featured_referrer = models.BooleanField(
        default=False, verbose_name='معرف ویژه'
    )
    featured_until = models.DateTimeField(
        null=True, blank=True, verbose_name='ویژه تا تاریخ'
    )
    has_used_referral = models.BooleanField(
        default=False, verbose_name='از کد معرف استفاده کرده؟'
    )
    referred_by = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='referrals',
        verbose_name='معرف'
    )
    has_used_first_discount = models.BooleanField(
        default=False, verbose_name='تخفیف ۱۰٪ اولین خرید استفاده شده؟'
    )

    # فروشگاه تستی
    has_used_trial = models.BooleanField(
        default=False, verbose_name='فروشگاه تستی استفاده شده؟'
    )
    
    PREFERRED_CONTACT_CHOICES = [
        ('sms', 'پیامک'),
        ('eitaa', 'ایتا'),
        ('telegram', 'تلگرام'),
        ('phone_call', 'تماس تلفنی'),
    ]
    preferred_contact = models.CharField(max_length=15, choices=PREFERRED_CONTACT_CHOICES, default='sms', verbose_name='روش تماس ترجیحی')
    
    SUBSCRIPTION_PLANS = [
        ('free', 'رایگان'),
        ('silver', 'نقره‌ای'),
        ('gold', 'طلایی'),
    ]
    subscription_plan = models.CharField(max_length=15, choices=SUBSCRIPTION_PLANS, default='free', verbose_name='پلن اشتراک')
    subscription_start = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ شروع اشتراک')
    subscription_expiry = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ پایان اشتراک')
    trial_used = models.BooleanField(default=False, verbose_name='دوره آزمایشی استفاده شده؟')
    
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name='تصویر پروفایل')
    birthday = models.DateField(null=True, blank=True, verbose_name='تاریخ تولد')
    
    # وضعیت امنیتی
    is_blocked = models.BooleanField(default=False, verbose_name='مسدود شده؟')
    blocked_reason = models.TextField(null=True, blank=True, verbose_name='دلیل مسدودیت')
    
    # هشدار
    score = models.IntegerField(default=0, verbose_name='امتیاز')
    warnings_count = models.IntegerField(default=0, verbose_name='تعداد هشدارها')
    last_warning_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ آخرین هشدار')
    last_warning_message = models.TextField(blank=True, default='', verbose_name='متن آخرین هشدار')
    
    # بن
    banned_until = models.DateTimeField(null=True, blank=True, verbose_name='بن تا تاریخ')
    ban_reason = models.TextField(blank=True, default='', verbose_name='دلیل بن')
    
    # نقش و دسترسی‌ها
    ROLE_CHOICES = [
        ('user', 'کاربر عادی'),
        ('admin', 'ادمین'),
        ('owner', 'مدیر'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user', verbose_name='نقش')
    admin_permissions = models.JSONField(default=dict, blank=True, verbose_name='دسترسی‌های ادمین')
    
    # اتصال به Person (هویت شخص)
    person = models.OneToOneField(
        'Person',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='user',
        verbose_name='شخص'
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ عضویت')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین به‌روزرسانی')
    
    class Meta:
        verbose_name = 'کاربر'
        verbose_name_plural = 'کاربران'
        indexes = [
            models.Index(fields=['phone']),
            models.Index(fields=['national_id']),
            models.Index(fields=['user_type']),
        ]
    
    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.phone})"
    
    @property
    def is_currently_banned(self):
        """آیا الان بن است؟"""
        from django.utils import timezone
        if not self.banned_until:
            return False
        return self.banned_until > timezone.now()
    
    @property
    def is_owner(self):
        return self.role == 'owner' or self.is_superuser
    
    @property
    def is_admin(self):
        return self.role == 'admin' or self.role == 'owner' or self.is_superuser
    
    @property
    def can_access_control(self):
        if self.is_owner:
            return True
        if self.role == 'admin':
            return self.admin_permissions.get('can_access_control', False)
        return False
    
    @property
    def can_hide_product(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_hide_product', False)
    
    @property
    def can_delete_product(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_delete_product', False)
    
    @property
    def can_restore_product(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_restore_product', False)
    
    @property
    def can_hide_shop(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_hide_shop', False)
    
    @property
    def can_restore_shop(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_restore_shop', False)
    
    @property
    def can_warn_user(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_warn_user', False)
    
    @property
    def can_ban_user(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_ban_user', False)
    
    @property
    def can_unban_user(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_unban_user', False)
    
    @property
    def can_give_score(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_give_score', False)
    
    @property
    def can_review_reports(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_review_reports', False)
    
    @property
    def can_view_logs(self):
        if self.is_owner:
            return True
        return self.admin_permissions.get('can_view_logs', False)
    
    @property
    def can_set_admin(self):
        """فقط مدیر می‌تونه ادمین تعیین کنه"""
        return self.is_owner
    
    @property
    def is_buyer(self):
        return 'buyer' in self.roles or self.user_type in ['buyer', 'hybrid']
    
    @property
    def is_seller(self):
        return 'seller' in self.roles or self.user_type in ['seller', 'hybrid']
    
    @property
    def is_courier(self):
        return 'courier' in self.roles or self.user_type == 'courier'
    
    @property
    def is_service_provider(self):
        return 'service_provider' in self.roles or self.user_type == 'service_provider'
    
    @property
    def subscription_active(self):
        if self.subscription_plan == 'free':
            return True
        if not self.subscription_expiry:
            return False
        return timezone.now() < self.subscription_expiry
    
    @property
    def monthly_order_limit(self):
        limits = {'free': 10, 'silver': 50, 'gold': float('inf')}
        return limits.get(self.subscription_plan, 10)
    
    @property
    def monthly_product_limit(self):
        limits = {'free': 10, 'silver': 50, 'gold': float('inf')}
        return limits.get(self.subscription_plan, 10)
    
    @property
    def monthly_service_limit(self):
        limits = {'free': 3, 'silver': 15, 'gold': float('inf')}
        return limits.get(self.subscription_plan, 3)


class OTPCode(models.Model):
    phone = models.CharField(max_length=15, verbose_name='شماره تلفن')
    code = models.CharField(max_length=6, verbose_name='کد')
    
    PURPOSE_CHOICES = [
        ('register', 'ثبت‌نام'),
        ('login', 'ورود'),
        ('order_confirm', 'تأیید سفارش'),
    ]
    purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES, default='register', verbose_name='هدف')
    
    is_used = models.BooleanField(default=False, verbose_name='استفاده شده؟')
    expires_at = models.DateTimeField(verbose_name='تاریخ انقضا')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    
    class Meta:
        verbose_name = 'کد تأیید'
        verbose_name_plural = 'کدهای تأیید'
        indexes = [
            models.Index(fields=['phone', 'purpose']),
        ]
    
    def __str__(self):
        return f"{self.phone} - {self.code}"
    
    @classmethod
    def generate(cls, phone, purpose='register'):
        # باطل کردن OTPهای قبلی
        cls.objects.filter(phone=phone, purpose=purpose, is_used=False).update(is_used=True)
        code = str(random.randint(10000, 99999))
        expires_at = timezone.now() + timezone.timedelta(minutes=5)
        otp = cls.objects.create(phone=phone, code=code, purpose=purpose, expires_at=expires_at)
        return otp
    
    @property
    def is_valid(self):
        return not self.is_used and timezone.now() < self.expires_at


class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet', verbose_name='کاربر')
    balance = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='موجودی (تومان)')
    frozen_balance = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='موجودی مسدود (تومان)')
    panel_credit = models.DecimalField(
        max_digits=12, decimal_places=0, default=0,
        verbose_name='اعتبار شارژ پنل (تومان)'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'کیف پول'
        verbose_name_plural = 'کیف پول‌ها'
    
    def __str__(self):
        return f"کیف پول {self.user.phone}: {self.balance:,} تومان"
    
    @property
    def available_balance(self):
        return self.balance - self.frozen_balance


class WalletTransaction(models.Model):
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions', verbose_name='کیف پول')
    
    TRANSACTION_TYPES = [
        ('deposit', '💰 شارژ کیف پول'),
        ('withdraw', '🏦 برداشت'),
        ('sale', '🛍️ درآمد فروش'),
        ('courier_fee', '🛵 هزینه پیک'),
        ('courier_income', '🛵 درآمد پیک'),
        ('refund', '↩️ بازگشت وجه'),
        ('commission', '📊 کارمزد راسته'),
        ('subscription', '⭐ شارژ اشتراک'),
        ('bonus', '🎁 هدیه'),
    ]
    
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES, verbose_name='نوع')
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='مبلغ (تومان)')
    balance_after = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='موجودی پس از تراکنش')
    description = models.CharField(max_length=255, verbose_name='توضیحات')
    
    reference_id = models.IntegerField(null=True, blank=True, verbose_name='شناسه مرجع')
    reference_type = models.CharField(max_length=50, null=True, blank=True, verbose_name='نوع مرجع')
    
    is_successful = models.BooleanField(default=True, verbose_name='موفق')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ')
    
    class Meta:
        verbose_name = 'تراکنش کیف پول'
        verbose_name_plural = 'تراکنش‌های کیف پول'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['wallet']),
            models.Index(fields=['transaction_type']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.wallet.user.phone}: {self.get_transaction_type_display()} {self.amount:,} تومان"


# ==================== ANTI-ABUSE ====================

class AbuseLog(models.Model):
    """ثبت تلاش‌های مشکوک و تقلب"""
    
    ACTION_CHOICES = [
        ('flagged', '🚩 پرچم‌گذاری'),
        ('blocked', '🚫 مسدود'),
        ('verified', '✅ تأیید هویت'),
        ('allowed', '🟢 مجاز'),
    ]
    
    # کاربر (اگر وجود داشته باشه)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='abuse_logs')
    
    # اطلاعات ثبت‌نام
    phone = models.CharField(max_length=15, null=True, blank=True, verbose_name='شماره تلفن')
    device_id = models.CharField(max_length=255, null=True, blank=True, db_index=True, verbose_name='شناسه دستگاه (FingerprintJS)')
    browser_id = models.CharField(max_length=255, null=True, blank=True, verbose_name='شناسه مرورگر (Local Storage)')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='آدرس IP')
    geo_location = models.CharField(max_length=255, null=True, blank=True, verbose_name='موقعیت جغرافیایی')
    
    # امتیاز ریسک
    risk_score = models.IntegerField(default=0, verbose_name='امتیاز ریسک (۰-۱۰۰)')
    risk_factors = models.JSONField(default=dict, verbose_name='عوامل ریسک')
    
    # اطلاعات دستگاه
    device_type = models.CharField(max_length=20, null=True, blank=True, verbose_name='نوع دستگاه')
    user_agent = models.TextField(null=True, blank=True, verbose_name='User Agent')
    
    # اقدام انجام شده
    action_taken = models.CharField(max_length=20, choices=ACTION_CHOICES, default='flagged', verbose_name='اقدام')
    
    # اطلاعات اضافه
    is_vpn = models.BooleanField(default=False, verbose_name='VPN/Proxy؟')
    is_emulator = models.BooleanField(default=False, verbose_name='شبیه‌ساز؟')
    is_rapid_signup = models.BooleanField(default=False, verbose_name='ثبت‌نام سریع؟')
    multiple_accounts_count = models.IntegerField(default=0, verbose_name='تعداد حساب‌های مرتبط')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ')
    
    class Meta:
        verbose_name = 'لاگ امنیتی'
        verbose_name_plural = 'لاگ‌های امنیتی'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone']),
            models.Index(fields=['device_id']),
            models.Index(fields=['ip_address']),
            models.Index(fields=['risk_score']),
        ]
    
    def __str__(self):
        return f"{self.phone or 'ناشناس'}: ریسک {self.risk_score}"
    
    @staticmethod
    def calculate_risk(device_id, browser_id, ip_address, phone, device_type='modern'):
        """محاسبه امتیاز ریسک با ۶ لایه"""
        risk = 0
        factors = {}
        
        # لایه ۱: بررسی تکراری بودن شماره
        if phone and User.objects.filter(phone=phone).exists():
            risk += 100
            factors['phone_duplicate'] = 100
        
        # لایه ۲: بررسی Device Fingerprint تکراری
        if device_id:
            existing = AbuseLog.objects.filter(device_id=device_id).exclude(phone=phone)
            if existing.exists():
                weight = 30 if device_type == 'modern' else 15
                risk += weight
                factors['device_fingerprint'] = weight
        
        # لایه ۳: بررسی Browser Fingerprint تکراری
        if browser_id:
            existing = AbuseLog.objects.filter(browser_id=browser_id).exclude(phone=phone)
            if existing.exists():
                weight = 20 if device_type == 'modern' else 30
                risk += weight
                factors['browser_fingerprint'] = weight
        
        # لایه ۴: بررسی IP
        if ip_address:
            # چک VPN/Proxy (ساده)
            if ip_address.startswith(('10.', '172.', '192.168.')):
                pass  # IP داخلی - نادیده بگیر
            else:
                existing = AbuseLog.objects.filter(ip_address=ip_address).exclude(phone=phone)
                if existing.exists():
                    risk += 40
                    factors['ip_match'] = 40
        
        # لایه ۵: ثبت‌نام سریع از یک دستگاه
        if device_id:
            recent = AbuseLog.objects.filter(
                device_id=device_id,
                created_at__gte=timezone.now() - timezone.timedelta(hours=24)
            ).count()
            if recent >= 2:
                risk += 30
                factors['rapid_signup'] = 30
        
        # لایه ۶: تعداد حساب‌های مرتبط
        if device_id:
            count = AbuseLog.objects.filter(device_id=device_id).count()
            if count >= 3:
                risk += 100
                factors['multiple_accounts'] = 100
        
        return min(risk, 100), factors
    
    @staticmethod
    def get_risk_level(score):
        """تعیین سطح ریسک"""
        if score >= 80:
            return 'high', '🚫 خطرناک - مسدود'
        elif score >= 60:
            return 'medium', '⚠️ مشکوک - نیاز به تأیید'
        elif score >= 30:
            return 'low', '🟡 کم'
        else:
            return 'normal', '🟢 عادی'

class Address(models.Model):
    """آدرس‌های ذخیره‌شده کاربر"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='addresses',
        verbose_name='کاربر'
    )
    title = models.CharField(max_length=50, verbose_name='عنوان')  # خانه، محل کار، ...
    receiver_name = models.CharField(max_length=100, verbose_name='نام گیرنده')
    receiver_phone = models.CharField(max_length=15, verbose_name='موبایل گیرنده')
    province = models.CharField(max_length=50, verbose_name='استان')
    city = models.CharField(max_length=50, verbose_name='شهر')
    postal_code = models.CharField(max_length=10, blank=True, default='', verbose_name='کد پستی')
    full_address = models.TextField(verbose_name='آدرس کامل')
    is_default = models.BooleanField(default=False, verbose_name='پیش‌فرض')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'آدرس'
        verbose_name_plural = 'آدرس‌ها'
        ordering = ['-is_default', '-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.city} ({self.user.phone})"
    
    def save(self, *args, **kwargs):
        # اگه is_default=True، بقیه رو False کن
        if self.is_default:
            Address.objects.filter(user=self.user, is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)

class Favorite(models.Model):
    """لیست علاقه‌مندی‌های کاربر"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorites',
        verbose_name='کاربر'
    )
    product = models.ForeignKey(
        'shops.Product',
        on_delete=models.CASCADE,
        related_name='favorites',
        verbose_name='محصول'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'علاقه‌مندی'
        verbose_name_plural = 'علاقه‌مندی‌ها'
        ordering = ['-created_at']
        unique_together = ['user', 'product']  # هر محصول فقط یه بار
    
    def __str__(self):
        return f"{self.user.phone} - {self.product.title}"

class Notification(models.Model):
    """نوتیفیکیشن کاربر"""
    
    NOTIF_TYPES = [
        ('order', 'سفارش'),
        ('payment', 'پرداخت'),
        ('shipment', 'ارسال'),
        ('discount', 'تخفیف'),
        ('system', 'سیستمی'),
        ('chat', 'چت'),
        ('alert', 'هشدار'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='کاربر'
    )
    notif_type = models.CharField(max_length=20, choices=NOTIF_TYPES, default='system', verbose_name='نوع')
    title = models.CharField(max_length=200, verbose_name='عنوان')
    message = models.TextField(verbose_name='متن')
    link = models.CharField(max_length=200, blank=True, default='', verbose_name='لینک')
    icon = models.CharField(max_length=10, blank=True, default='', verbose_name='آیکون')
    
    is_read = models.BooleanField(default=False, verbose_name='خوانده شده')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ')
    
    class Meta:
        verbose_name = 'نوتیفیکیشن'
        verbose_name_plural = 'نوتیفیکیشن‌ها'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
        ]
    
    def __str__(self):
        return f"{self.user.phone} - {self.title}"
    
    @staticmethod
    def create_notif(user, title, message, notif_type='system', link='', icon=''):
        """ساخت نوتیف سریع"""
        return Notification.objects.create(
            user=user,
            title=title,
            message=message,
            notif_type=notif_type,
            link=link,
            icon=icon,
        )


class Person(models.Model):
    """
    شخص حقیقی — مستقل از User.
    منبع حقیقت برای هویت همه اشخاص (کاربر، بدهکار، بستانکار، ...).
    هر شخص با کد ملی و شماره همراه یکتا شناخته می‌شه.
    می‌تونه به یک User وصل باشه (اگه حساب کاربری داره) یا نه.
    """

    GENDER_CHOICES = [
        ('male', 'مرد'),
        ('female', 'زن'),
        ('other', 'سایر'),
    ]

    MARITAL_STATUS_CHOICES = [
        ('single', 'مجرد'),
        ('married', 'متاهل'),
    ]

    national_id = models.CharField(
        max_length=10, unique=True, db_index=True,
        verbose_name='کد ملی'
    )
    first_name = models.CharField(max_length=100, verbose_name='نام')
    last_name = models.CharField(max_length=100, verbose_name='نام خانوادگی')
    phone = models.CharField(
        max_length=15, unique=True, db_index=True,
        verbose_name='شماره همراه'
    )
    gender = models.CharField(
        max_length=10, choices=GENDER_CHOICES, blank=True, default='',
        verbose_name='جنسیت'
    )
    marital_status = models.CharField(
        max_length=10, choices=MARITAL_STATUS_CHOICES, blank=True, default='',
        verbose_name='وضعیت تاهل'
    )
    birth_date = models.DateField(null=True, blank=True, verbose_name='تاریخ تولد')
    city = models.CharField(max_length=100, blank=True, default='', verbose_name='شهر')

    is_active = models.BooleanField(default=True, verbose_name='فعال')
    deleted_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ حذف')

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین بروزرسانی')

    class Meta:
        verbose_name = 'شخص'
        verbose_name_plural = 'اشخاص'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['national_id']),
            models.Index(fields=['phone']),
            models.Index(fields=['last_name', 'first_name']),
        ]

    def __str__(self):
        return f'{self.first_name} {self.last_name} ({self.national_id})'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    @property
    def has_user(self):
        """آیا این شخص حساب کاربری داره؟"""
        return hasattr(self, 'user') and self.user is not None


class OTPAttempt(models.Model):
    """ثبت تلاش‌های ناموفق OTP برای جلوگیری از brute-force"""
    phone = models.CharField(max_length=15, db_index=True)
    ip_address = models.CharField(max_length=45, blank=True, default='')
    attempts = models.IntegerField(default=0)
    last_attempt_at = models.DateTimeField(auto_now=True)
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'تلاش OTP'
        verbose_name_plural = 'تلاش‌های OTP'
        indexes = [
            models.Index(fields=['phone', '-last_attempt_at']),
        ]

    @classmethod
    def check_and_record(cls, phone, ip_address='', max_attempts=5, lock_minutes=15):
        """چک کن قفل نیست + ثبت تلاش. برگردون (is_locked, remaining)"""
        from django.utils import timezone
        from datetime import timedelta

        obj, _ = cls.objects.get_or_create(phone=phone, defaults={'ip_address': ip_address})

        # اگه قفل شده و هنوز منقضی نشده
        if obj.locked_until and obj.locked_until > timezone.now():
            remaining = int((obj.locked_until - timezone.now()).total_seconds() / 60)
            return True, remaining

        # اگه قفل منقضی شده، ریست کن
        if obj.locked_until and obj.locked_until <= timezone.now():
            obj.attempts = 0
            obj.locked_until = None

        obj.attempts += 1
        obj.ip_address = ip_address or obj.ip_address

        if obj.attempts >= max_attempts:
            obj.locked_until = timezone.now() + timedelta(minutes=lock_minutes)
            obj.save()
            return True, lock_minutes

        obj.save()
        return False, max_attempts - obj.attempts

    @classmethod
    def reset(cls, phone):
        """بعد از موفقیت، ریست کن"""
        cls.objects.filter(phone=phone).update(attempts=0, locked_until=None)


class Referral(models.Model):
    """
    تاریخچه معرفی — هر کاربر جدید که با کد معرف ثبت‌نام کرده.
    """
    referrer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='referrals_made',
        verbose_name='معرف'
    )
    referred = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='referral',
        verbose_name='کاربر معرفی‌شده'
    )
    referred_national_id = models.CharField(
        max_length=10, unique=True,
        verbose_name='کد ملی کاربر معرفی‌شده'
    )

    reward_amount = models.IntegerField(
        default=0, verbose_name='مبلغ پاداش (تومان)'
    )
    is_paid = models.BooleanField(
        default=False, verbose_name='آیا خرید کرده؟'
    )
    paid_at = models.DateTimeField(
        null=True, blank=True, verbose_name='تاریخ خرید'
    )
    reward_month = models.CharField(
        max_length=7, blank=True, default='',
        verbose_name='ماه شمسی پاداش (مثل 1403-08)'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'معرفی'
        verbose_name_plural = 'معرفی‌ها'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['referrer', '-created_at']),
            models.Index(fields=['reward_month']),
            models.Index(fields=['is_paid']),
        ]

    def __str__(self):
        return f'{self.referrer.phone} → {self.referred.phone}'


# ==================== Plan Config (تنظیمات پلن‌ها — فقط owner) ====================

class PlanConfig(models.Model):
    """تنظیمات قیمت‌گذاری پنل — فقط owner می‌تونه تغییر بده (تک‌رکورد)"""
    trial_shop_enabled = models.BooleanField(default=True, verbose_name='فروشگاه تستی فعال')
    trial_shop_days = models.IntegerField(default=1, verbose_name='مدت تست (روز)')
    trial_shop_products = models.IntegerField(default=3, verbose_name='تعداد محصول تستی')

    max_shops = models.IntegerField(default=5, verbose_name='حداکثر فروشگاه')
    price_per_shop = models.IntegerField(default=500000, verbose_name='قیمت هر فروشگاه (تومان/ماه)')

    min_products = models.IntegerField(default=10, verbose_name='حداقل محصول')
    max_products = models.IntegerField(default=100, verbose_name='حداکثر محصول')
    product_step = models.IntegerField(default=10, verbose_name='گام محصول')
    price_per_10_products = models.IntegerField(default=150000, verbose_name='قیمت هر ۱۰ محصول (تومان/ماه)')

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'تنظیمات پلن'
        verbose_name_plural = 'تنظیمات پلن‌ها'

    def __str__(self):
        return f'PlanConfig (فروشگاه: {self.price_per_shop:,} | محصول: {self.price_per_10_products:,})'

    @classmethod
    def get_config(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


# ==================== User Subscription (اشتراک کاربر) ====================

class UserSubscription(models.Model):
    """اشتراک پنل کاربر — انتخاب‌ها + قیمت + وضعیت"""
    user = models.OneToOneField(
        User, on_delete=models.CASCADE,
        related_name='subscription', verbose_name='کاربر'
    )

    is_trial = models.BooleanField(default=False, verbose_name='فروشگاه تستی')
    num_shops = models.IntegerField(default=1, verbose_name='تعداد فروشگاه')
    num_products = models.IntegerField(default=10, verbose_name='تعداد محصول')
    selected_features = models.JSONField(default=list, verbose_name='قابلیت‌های مالی انتخابی')

    total_price = models.IntegerField(default=0, verbose_name='جمع کل (تومان)')
    discount_amount = models.IntegerField(default=0, verbose_name='تخفیف (تومان)')
    final_price = models.IntegerField(default=0, verbose_name='قیمت نهایی (تومان)')

    is_active = models.BooleanField(default=False, verbose_name='فعال')
    activated_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ فعال‌سازی')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ انقضا')

    terms_accepted = models.BooleanField(default=False, verbose_name='قوانین پذیرفته شد')
    terms_accepted_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ پذیرش قوانین')

    # وضعیت پرداخت
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'در انتظار پرداخت'),
        ('paid', 'پرداخت شده'),
        ('failed', 'ناموفق'),
    ]
    payment_status = models.CharField(
        max_length=10, choices=PAYMENT_STATUS_CHOICES, default='pending',
        verbose_name='وضعیت پرداخت'
    )
    payment_reference = models.CharField(
        max_length=100, blank=True, default='',
        verbose_name='شماره تراکنش'
    )

    # تاریخچه تمدید
    renewed_from = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='renewals', verbose_name='تمدید از'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'اشتراک کاربر'
        verbose_name_plural = 'اشتراک‌های کاربران'

    def __str__(self):
        return f'{self.user.phone} - {self.total_price:,} تومان'

    @property
    def is_expired(self):
        from django.utils import timezone
        if not self.expires_at:
            return False
        return self.expires_at < timezone.now()

    @property
    def is_currently_active(self):
        return self.is_active and not self.is_expired


# ==================== Panel Feature (قابلیت‌های پنل — درختی) ====================

class PanelFeature(models.Model):
    """قابلیت‌های قابل نمایش در «پنل خودت را بساز» — با پشتیبانی از زیرشاخه"""
    key = models.CharField(
        max_length=50, unique=True,
        verbose_name='کلید (ثابت)',
        help_text='کلید ثابت — به منطق بک‌اند وصل می‌شه'
    )
    label = models.CharField(max_length=100, verbose_name='عنوان نمایشی')
    price = models.IntegerField(default=0, verbose_name='قیمت ماهانه (تومان)')
    is_visible = models.BooleanField(default=True, verbose_name='نمایش در پنل')
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='children',
        verbose_name='والد'
    )
    order = models.IntegerField(default=0, verbose_name='ترتیب')
    icon = models.CharField(max_length=50, blank=True, default='', verbose_name='آیکون')
    description = models.TextField(blank=True, default='', verbose_name='توضیح')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'قابلیت پنل'
        verbose_name_plural = 'قابلیت‌های پنل'
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.label} ({self.key})'

    @property
    def is_root(self):
        return self.parent is None

    @classmethod
    def get_tree(cls):
        """درخت کامل قابلیت‌ها (فقط قابل نمایش)"""
        roots = cls.objects.filter(parent__isnull=True, is_visible=True)
        result = []
        for root in roots:
            result.append(cls._build_node(root))
        return result

    @classmethod
    def _build_node(cls, node):
        return {
            'id': node.id,
            'key': node.key,
            'label': node.label,
            'price': node.price,
            'is_visible': node.is_visible,
            'order': node.order,
            'icon': node.icon,
            'description': node.description,
            'children': [
                cls._build_node(child)
                for child in node.children.filter(is_visible=True).order_by('order')
            ],
        }
