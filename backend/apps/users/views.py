from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from drf_spectacular.utils import extend_schema

from .models import User, OTPCode, AbuseLog
from .serializers import RequestOTPSerializer, VerifyOTPSerializer






# ==================== Panel Credit Helper ====================

def _get_panel_credit_info(user):
    """اطلاعات اعتبار شارژ پنل: کل، سقف ماهانه، قابل برداشت، مازاد"""
    from .models import Wallet
    wallet, _ = Wallet.objects.get_or_create(user=user)
    total = int(wallet.panel_credit or 0)

    # سقف ماهانه بر اساس وضعیت
    if user.is_featured_referrer:
        # اولین ماه ویژه: featured_until > now (تازه ویژه شده)
        cap = 300000  # پیش‌فرض (ماه‌های بعد)
        if user.featured_until and user.featured_until > timezone.now():
            cap = 500000
    else:
        cap = 300000

    available = min(total, cap)
    surplus = max(0, total - cap)

    return {
        'panel_credit': total,
        'monthly_cap': cap,
        'available_this_month': available,
        'surplus': surplus,
        'is_featured': user.is_featured_referrer,
    }




# ==================== Panel Discount Calculator ====================

def calculate_panel_discount(user, panel_price=0):
    """
    محاسبه تخفیف خرید پنل.
    برمی‌گردونه: {'type', 'percent', 'amount', 'final_price', 'description'}
    """
    # ۱. ۱۰٪ اولین خرید (اگه referred_by داره و استفاده نکرده)
    if user.referred_by and not user.has_used_first_discount:
        discount_amount = int(panel_price * 10 / 100) if panel_price else 0
        return {
            'type': 'first_purchase',
            'percent': 10,
            'amount': discount_amount,
            'final_price': max(0, panel_price - discount_amount),
            'description': '۱۰٪ تخفیف اولین خرید (کد معرف)',
        }

    # ۲. تخفیف از panel_credit (با سقف ماهانه)
    info = _get_panel_credit_info(user)
    if info['available_this_month'] > 0:
        discount_amount = info['available_this_month']
        if panel_price:
            discount_amount = min(discount_amount, panel_price)
        return {
            'type': 'credit',
            'percent': 0,
            'amount': discount_amount,
            'final_price': max(0, panel_price - discount_amount) if panel_price else 0,
            'description': 'تخفیف از اعتبار شارژ پنل',
        }

    # ۳. بدون تخفیف
    return {
        'type': 'none',
        'percent': 0,
        'amount': 0,
        'final_price': panel_price,
        'description': '',
    }


# ==================== Featured Status Helper ====================

def _update_user_featured_status(user):
    """چک و آپدیت وضعیت ویژه یک کاربر (بعد از لاگین)"""
    if not user.referral_code:
        return
    from apps.users.models import Referral
    import jdatetime

    today = timezone.now().date()
    j_today = jdatetime.date.fromgregorian(date=today)
    year, month = j_today.year, j_today.month
    if month == 1:
        year -= 1
        month = 12
    else:
        month -= 1
    last_month = f'{year:04d}-{month:02d}'

    count = Referral.objects.filter(
        referrer=user, reward_month=last_month
    ).count()

    changed = False
    if count >= 5 and not user.is_featured_referrer:
        user.is_featured_referrer = True
        changed = True
    elif user.is_featured_referrer and count == 0:
        user.is_featured_referrer = False
        changed = True

    if changed:
        user.save(update_fields=['is_featured_referrer'])


@extend_schema(request=RequestOTPSerializer, description='ارسال کد تأیید به شماره تلفن')
@api_view(['POST'])
@permission_classes([AllowAny])
def request_otp(request):
    serializer = RequestOTPSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    phone = serializer.validated_data['phone']
    purpose = serializer.validated_data['purpose']
    
    if len(phone) != 11 or not phone.startswith('09'):
        return Response({'error': 'شماره تلفن نامعتبر است.'}, status=status.HTTP_400_BAD_REQUEST)
    
    # ====== لایه ضد تقلب ======
    if purpose == 'register':
        device_id = request.data.get('device_id')
        ip_address = request.META.get('REMOTE_ADDR', '0.0.0.0')
        
        risk_score, factors = AbuseLog.calculate_risk(
            device_id=device_id,
            browser_id=None,
            ip_address=ip_address,
            phone=phone,
        )
        
        if risk_score >= 80:
            return Response(
                {'error': 'ثبت‌نام شما به دلیل الگوی استفاده مشکوک امکان‌پذیر نیست.'},
                status=status.HTTP_403_FORBIDDEN
            )
    # ===========================
    
    if purpose == 'register' and User.objects.filter(phone=phone).exists():
        return Response({'error': 'این شماره قبلاً ثبت‌نام کرده است.'}, status=status.HTTP_409_CONFLICT)
    
    # Rate limit: جلوگیری از ارسال پشت‌سرهم OTP (۶۰ ثانیه)
    recent_otp = OTPCode.objects.filter(
        phone=phone, purpose=purpose,
        created_at__gt=timezone.now() - timezone.timedelta(seconds=60),
    ).order_by('-created_at').first()
    if recent_otp and recent_otp.expires_at > timezone.now():
        remaining = int((recent_otp.created_at + timezone.timedelta(seconds=60) - timezone.now()).total_seconds())
        return Response(
            {
                'error': f'لطفاً {max(remaining, 1)} ثانیه دیگر تلاش کنید.',
                'retry_after': max(remaining, 1),
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS
        )
    
    otp = OTPCode.generate(phone, purpose)
    
    return Response({
        'message': 'کد تأیید ارسال شد.',
        'code': otp.code,
        'expires_at': otp.expires_at,
    })


@extend_schema(request=VerifyOTPSerializer, description='تأیید کد و ثبت‌نام/ورود')
@api_view(['POST'])
@permission_classes([AllowAny])
def verify_otp(request):
    serializer = VerifyOTPSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    phone = serializer.validated_data['phone']
    code = serializer.validated_data['code']
    purpose = serializer.validated_data['purpose']
    user_type = serializer.validated_data['user_type']
    
    # چک brute-force
    from .models import OTPAttempt
    ip = request.META.get('REMOTE_ADDR', '0.0.0.0')
    is_locked, info = OTPAttempt.check_and_record(phone, ip)
    if is_locked:
        return Response(
            {'error': f'تعداد تلاش‌های ناموفق زیاد است. لطفاً {info} دقیقه دیگر تلاش کنید.'},
            status=status.HTTP_429_TOO_MANY_REQUESTS
        )
    
    # همه OTPهای معتبر رو چک کن (نه فقط latest)
    otps = OTPCode.objects.filter(
        phone=phone, purpose=purpose, is_used=False, expires_at__gt=timezone.now()
    ).order_by('-created_at')

    otp = None
    for candidate in otps:
        if candidate.code == code:
            otp = candidate
            break

    if otp is None:
        return Response({'error': 'کد نامعتبر یا منقضی شده است.'}, status=status.HTTP_400_BAD_REQUEST)
    
    otp.is_used = True
    otp.save()
    
    # موفقیت → ریست تلاش‌ها
    OTPAttempt.reset(phone)
    
    # ===== purpose='login' (جریان جدید) =====
    if purpose == 'login':
        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            # کاربر جدید → User نساز! فقط signup_token بده
            from rest_framework_simplejwt.tokens import AccessToken
            from datetime import timedelta as _td

            signup_token = AccessToken()
            signup_token.set_exp(lifetime=_td(minutes=30))
            signup_token['phone'] = phone
            signup_token['purpose'] = 'signup'
            signup_token['user_type'] = user_type

            return Response({
                'is_new_user': True,
                'signup_token': str(signup_token),
                'message': 'کد تأیید شد. لطفاً پروفایل خود را تکمیل کنید.',
            }, status=status.HTTP_200_OK)
        
        # بررسی مسدودیت
        if user.is_blocked:
            return Response(
                {'error': f'حساب شما مسدود شده است. دلیل: {user.blocked_reason}'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # چک بن تا تاریخ
        if user.is_currently_banned:
            import jdatetime
            try:
                local_dt = timezone.localtime(user.banned_until)
                jalali_date = jdatetime.datetime.fromgregorian(datetime=local_dt).strftime('%Y/%m/%d')
                jalali_time = local_dt.strftime('%H:%M')
            except Exception:
                jalali_date = user.banned_until.strftime('%Y-%m-%d')
                jalali_time = user.banned_until.strftime('%H:%M')
            
            return Response(
                {'error': f'شما توسط مدیر تا تاریخ {jalali_date} ساعت {jalali_time} مسدود شده‌اید.' + (f' دلیل: {user.ban_reason}' if user.ban_reason else '')},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # اگه بن منقضی شده، خودکار آزاد کن
        if user.banned_until and not user.is_currently_banned:
            user.banned_until = None
            user.ban_reason = ''
            user.is_blocked = False
            user.blocked_reason = ''
            user.save()
        
        message = 'ورود با موفقیت انجام شد.'
        
        # چک وضعیت ویژه
        _update_user_featured_status(user)
        # چک انقضای فروشگاه تستی
        _expire_trial_shops_for_user(user)
    
    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = RefreshToken.for_user(user)
    
    from .serializers import UserSerializer
    
    response = Response({
        'message': message,
        'access_token': str(refresh.access_token),
        'user': UserSerializer(user).data,
    })
    response.set_cookie(
        'refresh_token',
        str(refresh),
        max_age=3 * 24 * 60 * 60,
        httponly=True,
        samesite='Lax',
        secure=False,  # production: True
    )
    return response


@extend_schema(description='دریافت اطلاعات کاربر لاگین‌کرده')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    from .serializers import UserSerializer
    user = request.user
    data = UserSerializer(user).data
    # فیلدهای اشتراک
    data['subscription_expiry'] = user.subscription_expiry
    data['subscription_active'] = user.subscription_active
    data['monthly_order_limit'] = user.monthly_order_limit
    data['monthly_product_limit'] = user.monthly_product_limit
    data['monthly_service_limit'] = user.monthly_service_limit
    data['is_staff'] = user.is_staff
    data['role'] = user.role
    data['is_owner'] = user.is_owner
    data['is_admin'] = user.is_admin
    data['can_access_control'] = user.can_access_control
    data['admin_permissions'] = user.admin_permissions
    data['can_hide_product'] = user.can_hide_product
    data['can_delete_product'] = user.can_delete_product
    data['can_restore_product'] = user.can_restore_product
    data['can_hide_shop'] = user.can_hide_shop
    data['can_restore_shop'] = user.can_restore_shop
    data['can_warn_user'] = user.can_warn_user
    data['can_ban_user'] = user.can_ban_user
    data['can_unban_user'] = user.can_unban_user
    data['can_give_score'] = user.can_give_score
    data['can_review_reports'] = user.can_review_reports
    data['can_view_logs'] = user.can_view_logs
    data['can_set_admin'] = user.can_set_admin
    return Response(data)

# ═══════════════════════════════════════════════════════════
# پروفایل خریدار
# ═══════════════════════════════════════════════════════════

@extend_schema(description='دریافت پروفایل')
@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def profile_view(request):
    """GET: دریافت، PATCH: ویرایش"""
    from .serializers import UserSerializer
    
    if request.method == 'GET':
        return Response(UserSerializer(request.user).data)
    
    try:
        # آواتار
        if 'avatar' in request.FILES:
            request.user.avatar = request.FILES['avatar']
        
        # فیلدهای متنی
        for field in ['first_name', 'last_name', 'email']:
            if field in request.data:
                setattr(request.user, field, request.data[field] or '')
        
        # national_id — باید None باشه اگه خالی
        if 'national_id' in request.data:
            nid = request.data['national_id']
            if nid and len(str(nid)) == 10:
                # چک تکراری
                from .models import User
                existing = User.objects.filter(national_id=nid).exclude(id=request.user.id).first()
                if existing:
                    return Response({'error': 'این کد ملی قبلاً ثبت شده'}, status=status.HTTP_400_BAD_REQUEST)
                request.user.national_id = nid
            else:
                request.user.national_id = None
        
        # birthday
        if 'birthday' in request.data:
            bd = request.data['birthday']
            if bd:
                from datetime import datetime
                try:
                    request.user.birthday = datetime.strptime(bd, '%Y-%m-%d').date()
                except:
                    pass
            else:
                request.user.birthday = None
        
        request.user.save()
        return Response(UserSerializer(request.user).data)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(description='لیست آدرس‌ها')
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def address_list(request):
    """GET: لیست، POST: افزودن"""
    from .models import Address
    from .serializers import AddressSerializer
    
    if request.method == 'GET':
        addresses = Address.objects.filter(user=request.user)
        return Response(AddressSerializer(addresses, many=True).data)
    
    # POST
    serializer = AddressSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(description='ویرایش/حذف آدرس')
@api_view(['PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def address_detail(request, address_id):
    from .models import Address
    from .serializers import AddressSerializer
    
    try:
        address = Address.objects.get(id=address_id, user=request.user)
    except Address.DoesNotExist:
        return Response({'error': 'یافت نشد'}, status=status.HTTP_404_NOT_FOUND)
    
    if request.method == 'DELETE':
        address.delete()
        return Response({'message': 'حذف شد'})
    
    # PATCH
    serializer = AddressSerializer(address, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(description='لیست علاقه‌مندی‌ها')
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def favorite_list(request):
    """GET: لیست، POST: افزودن"""
    from .models import Favorite
    from .serializers import FavoriteSerializer
    
    if request.method == 'GET':
        favorites = Favorite.objects.filter(user=request.user).select_related('product')
        return Response(FavoriteSerializer(favorites, many=True).data)
    
    # POST
    product_id = request.data.get('product')
    if not product_id:
        return Response({'error': 'product الزامی'}, status=status.HTTP_400_BAD_REQUEST)
    
    fav, created = Favorite.objects.get_or_create(user=request.user, product_id=product_id)
    if created:
        return Response(FavoriteSerializer(fav).data, status=status.HTTP_201_CREATED)
    return Response({'error': 'قبلاً اضافه شده'}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(description='حذف علاقه‌مندی')
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def favorite_delete(request, product_id):
    from .models import Favorite
    
    try:
        fav = Favorite.objects.get(user=request.user, product_id=product_id)
        fav.delete()
        return Response({'message': 'حذف شد'})
    except Favorite.DoesNotExist:
        return Response({'error': 'یافت نشد'}, status=status.HTTP_404_NOT_FOUND)


@extend_schema(description='اطلاعات کیف پول')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def wallet_info(request):
    from .models import Wallet
    from .serializers import WalletSerializer
    
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    return Response(WalletSerializer(wallet).data)

# ═══════════════════════════════════════════════════════════
# نوتیفیکیشن‌ها
# ═══════════════════════════════════════════════════════════

@extend_schema(description='لیست نوتیفیکیشن‌ها')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notification_list(request):
    from .models import Notification
    from .serializers import NotificationSerializer
    
    notifs = Notification.objects.filter(user=request.user)[:50]
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    
    return Response({
        'notifications': NotificationSerializer(notifs, many=True).data,
        'unread_count': unread_count,
    })


@extend_schema(description='تعداد خوانده‌نشده‌ها')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notification_unread_count(request):
    from .models import Notification
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return Response({'unread_count': count})


@extend_schema(description='خواندن نوتیفیکیشن')
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def notification_mark_read(request, notif_id):
    from .models import Notification
    from .serializers import NotificationSerializer
    
    try:
        notif = Notification.objects.get(id=notif_id, user=request.user)
    except Notification.DoesNotExist:
        return Response({'error': 'یافت نشد'}, status=status.HTTP_404_NOT_FOUND)
    
    notif.is_read = True
    notif.save()
    return Response(NotificationSerializer(notif).data)


@extend_schema(description='خواندن همه نوتیفیکیشن‌ها')
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def notification_mark_all_read(request):
    from .models import Notification
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return Response({'message': 'همه خوانده شدند'})


@extend_schema(description='حذف نوتیفیکیشن')
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def notification_delete(request, notif_id):
    from .models import Notification
    try:
        notif = Notification.objects.get(id=notif_id, user=request.user)
        notif.delete()
        return Response({'message': 'حذف شد'})
    except Notification.DoesNotExist:
        return Response({'error': 'یافت نشد'}, status=status.HTTP_404_NOT_FOUND)

@extend_schema(description='تنظیم دسترسی‌های ادمین (فقط مدیر)')
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def set_admin_permissions(request, user_id):
    """مدیر دسترسی‌های یه کاربر رو تنظیم می‌کنه"""
    if not request.user.is_owner:
        return Response({'error': 'فقط مدیر دسترسی دارد'}, status=status.HTTP_403_FORBIDDEN)
    
    from .models import User
    
    try:
        target = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response({'error': 'کاربر یافت نشد'}, status=status.HTTP_404_NOT_FOUND)
    
    # اگه target خود مدیره، نمی‌تونه تغییر بده
    if target.is_owner:
        return Response({'error': 'نمی‌توانید دسترسی مدیر را تغییر دهید'}, status=status.HTTP_400_BAD_REQUEST)
    
    is_admin = request.data.get('is_admin', False)
    permissions = request.data.get('permissions', {})
    
    if is_admin:
        target.role = 'admin'
        target.is_staff = True
    else:
        target.role = 'user'
        target.is_staff = False
        permissions = {}
    
    # ذخیره دسترسی‌ها
    target.admin_permissions = permissions
    target.save()
    
    return Response({
        'success': True,
        'message': f'دسترسی‌های {target.phone} تنظیم شد',
        'role': target.role,
        'admin_permissions': target.admin_permissions,
    })


# ==================== Token Refresh / Logout ====================

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.conf import settings


REFRESH_COOKIE_NAME = 'refresh_token'
REFRESH_MAX_AGE = 3 * 24 * 60 * 60  # ۳ روز


@extend_schema(description='تمدید access_token با refresh_token (cookie)')
@api_view(['POST'])
@permission_classes([AllowAny])
def refresh_token_view(request):
    """خواندن refresh_token از httpOnly cookie و صدور access جدید"""
    raw_refresh = request.COOKIES.get(REFRESH_COOKIE_NAME)
    if not raw_refresh:
        return Response({'error': 'نشست شما منقضی شده است.'}, status=status.HTTP_401_UNAUTHORIZED)

    try:
        refresh = RefreshToken(raw_refresh)
        user = User.objects.filter(id=refresh['user_id']).first()
        if not user or not user.is_active:
            return Response({'error': 'کاربر معتبر نیست.'}, status=status.HTTP_401_UNAUTHORIZED)

        if user.is_currently_banned:
            return Response(
                {'error': 'حساب شما مسدود است.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        new_access = str(refresh.access_token)

        # ROTATE_REFRESH_TOKENS=True → توکن جدید
        new_refresh = str(refresh)
        if settings.SIMPLE_JWT.get('ROTATE_REFRESH_TOKENS'):
            try:
                refresh.blacklist()
            except Exception:
                pass
            new_refresh_obj = RefreshToken.for_user(user)
            new_refresh = str(new_refresh_obj)

        response = Response({'access_token': new_access})
        response.set_cookie(
            REFRESH_COOKIE_NAME,
            new_refresh,
            max_age=REFRESH_MAX_AGE,
            httponly=True,
            samesite='Lax',
            secure=False,  # production: True
        )
        return response
    except TokenError:
        return Response({'error': 'نشست شما منقضی شده است.'}, status=status.HTTP_401_UNAUTHORIZED)


@extend_schema(description='خروج — پاک کردن cookie و blacklist توکن')
@api_view(['POST'])
@permission_classes([AllowAny])
def logout_view(request):
    """خروج: پاک کردن refresh cookie + blacklist"""
    raw_refresh = request.COOKIES.get(REFRESH_COOKIE_NAME)
    if raw_refresh:
        try:
            RefreshToken(raw_refresh).blacklist()
        except Exception:
            pass

    response = Response({'message': 'خروج موفق'})
    response.delete_cookie(REFRESH_COOKIE_NAME)
    return response


# ==================== Complete Profile (ثبت‌نام خودکار) ====================

@extend_schema(
    description='تکمیل پروفایل بعد از ثبت‌نام خودکار (نیاز به signup_token)',
)
@api_view(['POST'])
@permission_classes([AllowAny])
@authentication_classes([])
def complete_profile(request):
    """تکمیل پروفایل: ساخت Person + User + اتصال + صدور JWT"""
    from rest_framework_simplejwt.tokens import AccessToken
    from .serializers import CompleteProfileSerializer, UserSerializer
    from apps.users.models import Person

    # 1. خواندن signup_token از هدر
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return Response({'error': 'توکن ثبت‌نام یافت نشد.'}, status=status.HTTP_401_UNAUTHORIZED)

    raw_token = auth_header.split(' ', 1)[1]
    try:
        token = AccessToken(raw_token)
        if token.get('purpose') != 'signup':
            return Response({'error': 'توکن نامعتبر.'}, status=status.HTTP_401_UNAUTHORIZED)
        phone = token.get('phone')
        user_type = token.get('user_type', 'buyer')
    except Exception:
        return Response({'error': 'توکن منقضی شده.'}, status=status.HTTP_401_UNAUTHORIZED)

    if not phone:
        return Response({'error': 'شماره همراه در توکن نیست.'}, status=status.HTTP_400_BAD_REQUEST)

    # 2. اگه User از قبل ساخته شده (دو بار submit) → خطا
    if User.objects.filter(phone=phone).exists():
        return Response({'error': 'این شماره قبلاً ثبت‌نام کرده است.'}, status=status.HTTP_409_CONFLICT)

    # 3. اعتبارسنجی فرم
    serializer = CompleteProfileSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    # 4. چک تکراری نبودن کد ملی
    if Person.objects.filter(national_id=data['national_id']).exists():
        return Response(
            {'error': 'این کد ملی قبلاً ثبت شده است.'},
            status=status.HTTP_409_CONFLICT,
        )

    # 5. ساخت Person
    person = Person.objects.create(
        national_id=data['national_id'],
        first_name=data['first_name'],
        last_name=data['last_name'],
        phone=phone,
        gender=data.get('gender', '') or '',
        marital_status=data.get('marital_status', '') or '',
        birth_date=data.get('birth_date'),
        city=data.get('city', '') or '',
    )

    # 6. نقش‌ها
    roles = ['buyer']
    if user_type in ['seller', 'courier', 'service_provider']:
        roles.append(user_type)
    elif user_type == 'hybrid':
        roles.append('seller')

    # 7. ساخت User
    user = User.objects.create_user(
        username=phone,
        phone=phone,
        person=person,
        user_type=user_type,
        roles=roles,
        first_name=data['first_name'],
        last_name=data['last_name'],
        trial_used=True,
        subscription_plan='free',
        subscription_start=timezone.now(),
        subscription_expiry=timezone.now() + timezone.timedelta(days=14),
    )

    # 8. ثبت لاگ امنیتی
    AbuseLog.objects.create(
        user=user, phone=phone,
        device_id=request.data.get('device_id'),
        ip_address=request.META.get('REMOTE_ADDR', '0.0.0.0'),
        risk_score=0, action_taken='allowed',
    )

    # 9. کد معرف: ست کردن referred_by + ساخت Referral
    from apps.users.models import Referral
    referral_code = data.get('referral_code', '').strip()
    referrer = None
    has_referral = False

    if referral_code:
        referrer = User.objects.filter(referral_code=referral_code).first()
        if referrer:
            has_referral = True

    # اگه کد معرف نداشت یا نامعتبر بود → به owner متصل کن
    if not referrer:
        referrer = User.objects.filter(role='owner').first()
        if not referrer:
            referrer = User.objects.filter(is_superuser=True).first()

    if referrer:
        user.referred_by = referrer
        user.has_used_referral = has_referral
        user.save(update_fields=['referred_by', 'has_used_referral'])
        Referral.objects.create(
            referrer=referrer,
            referred=user,
            referred_national_id=person.national_id,
            is_paid=False,
        )

    # 10. صدور JWT
    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = RefreshToken.for_user(user)

    response = Response({
        'message': f'{person.first_name} عزیز خوش آمدی',
        'access_token': str(refresh.access_token),
        'user': UserSerializer(user).data,
    }, status=status.HTTP_201_CREATED)
    response.set_cookie(
        'refresh_token', str(refresh),
        max_age=3 * 24 * 60 * 60,
        httponly=True, samesite='Lax', secure=False,
    )
    return response


# ==================== Check Referral ====================

@extend_schema(description='اعتبارسنجی کد معرف (کد ملی معرف فعال)')
@api_view(['POST'])
@permission_classes([AllowAny])
def check_referral(request):
    """چک کن کد ملی معرف معتبره: Person وجود داره + User وصل شده + referral_code فعاله"""
    from apps.users.models import Person

    national_id = (request.data.get('national_id') or '').strip()

    if not national_id or len(national_id) != 10 or not national_id.isdigit():
        return Response({'valid': False, 'error': 'کد ملی باید ۱۰ رقم باشد.'}, status=status.HTTP_400_BAD_REQUEST)

    # چک‌سام
    if national_id in ['0000000000', '1111111111', '2222222222', '3333333333',
                       '4444444444', '5555555555', '6666666666', '7777777777',
                       '8888888888', '9999999999']:
        return Response({'valid': False, 'error': 'کد ملی نامعتبر است.'}, status=status.HTTP_400_BAD_REQUEST)

    check = int(national_id[9])
    s = sum(int(national_id[i]) * (10 - i) for i in range(9)) % 11
    if (s < 2 and check != s) or (s >= 2 and check != 11 - s):
        return Response({'valid': False, 'error': 'کد ملی نامعتبر است.'}, status=status.HTTP_400_BAD_REQUEST)

    # Person با این کد ملی
    person = Person.objects.filter(national_id=national_id).first()
    if not person:
        return Response({'valid': False, 'error': 'این کد ملی در سایت ثبت نشده است.'}, status=status.HTTP_404_NOT_FOUND)

    # User وصل شده + referral_code فعال (یعنی پنل خریده)
    user = User.objects.filter(person=person, referral_code=national_id).first()
    if not user:
        return Response({'valid': False, 'error': 'این شخص هنوز پنل نخریده و کد معرفش فعال نیست.'}, status=status.HTTP_400_BAD_REQUEST)

    return Response({
        'valid': True,
        'message': f'{person.first_name} {person.last_name} به عنوان معرف تأیید شد.',
        'referrer_name': f'{person.first_name} {person.last_name}',
    })


# ==================== Referral Tree (چارت درختی، فقط owner) ====================

@extend_schema(description='چارت درختی معرفی — فقط مدیر (owner)')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def referral_tree(request):
    """چارت درختی: معرف‌ها و زیرمجموعه‌هاشون — فقط owner"""
    if not request.user.is_owner:
        return Response(
            {'error': 'فقط مدیر به این بخش دسترسی دارد.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    from apps.users.models import Referral

    def build_node(user):
        """ساخت یک گره از چارت (بازگشتی)"""
        referrals = Referral.objects.filter(referrer=user).select_related('referred__person')
        children = []
        for ref in referrals:
            child_node = build_node(ref.referred)
            child_node['is_paid'] = ref.is_paid
            child_node['reward_amount'] = ref.reward_amount
            child_node['reward_month'] = ref.reward_month
            child_node['paid_at'] = ref.paid_at
            child_node['joined_at'] = ref.created_at
            children.append(child_node)

        person = user.person
        return {
            'id': user.id,
            'name': f'{person.first_name} {person.last_name}'.strip() if person else user.phone,
            'phone': user.phone,
            'national_id': person.national_id if person else '',
            'gender': person.gender if person else '',
            'marital_status': person.marital_status if person else '',
            'birth_date': person.birth_date.isoformat() if person and person.birth_date else None,
            'city': person.city if person else '',
            'is_featured': user.is_featured_referrer,
            'referral_code': user.referral_code,
            'total_referrals': referrals.count(),
            'total_reward': sum(r.reward_amount for r in referrals),
            'joined_at': user.created_at.isoformat() if user.created_at else None,
            'children': children,
        }

    # ریشه‌ها: همه‌ی کسایی که معرفی کردن (شامل owner)
    roots_qs = User.objects.filter(referrals_made__isnull=False).distinct()
    roots = [build_node(u) for u in roots_qs]

    return Response({
        'roots': roots,
        'total_roots': len(roots),
    })


# ==================== Impersonate (ورود به داشبورد کاربر) ====================

@extend_schema(description='ورود به داشبورد کاربر (فقط owner)')
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def impersonate_user(request, user_id):
    """owner می‌تونه به‌عنوان هر کاربری وارد بشه"""
    if not request.user.is_owner:
        return Response(
            {'error': 'فقط مدیر می‌تواند به داشبورد کاربران وارد شود.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    try:
        target = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response({'error': 'کاربر یافت نشد.'}, status=status.HTTP_404_NOT_FOUND)

    if target.id == request.user.id:
        return Response({'error': 'نمی‌توانید به داشبورد خودتان وارد شوید.'}, status=status.HTTP_400_BAD_REQUEST)

    from rest_framework_simplejwt.tokens import RefreshToken
    refresh = RefreshToken.for_user(target)
    refresh['impersonated_by'] = request.user.id

    from .serializers import UserSerializer
    response = Response({
        'message': f'ورود به داشبورد {target.phone}',
        'access_token': str(refresh.access_token),
        'user': UserSerializer(target).data,
        'impersonated_by': request.user.id,
    })
    response.set_cookie(
        'refresh_token', str(refresh),
        max_age=3 * 24 * 60 * 60,
        httponly=True, samesite='Lax', secure=False,
    )
    return response


# ==================== Panel Credit (اطلاعات اعتبار شارژ پنل) ====================

@extend_schema(description='اطلاعات اعتبار شارژ پنل (کل، سقف، قابل برداشت، مازاد)')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def panel_credit_info(request):
    """اطلاعات کامل اعتبار شارژ پنل"""
    return Response(_get_panel_credit_info(request.user))


# ==================== Plan Config ====================

@extend_schema(description='دریافت تنظیمات پلن (همه)')
@api_view(['GET'])
@permission_classes([AllowAny])
def plan_config_get(request):
    from .models import PlanConfig
    from .serializers import PlanConfigSerializer
    config = PlanConfig.get_config()
    return Response(PlanConfigSerializer(config).data)


@extend_schema(description='تغییر تنظیمات پلن (فقط owner)')
@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def plan_config_update(request):
    if not request.user.is_owner:
        return Response({'error': 'فقط مدیر می‌تواند تنظیمات را تغییر دهد.'}, status=status.HTTP_403_FORBIDDEN)

    from .models import PlanConfig
    from .serializers import PlanConfigSerializer
    config = PlanConfig.get_config()
    serializer = PlanConfigSerializer(config, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


# ==================== Subscription Calculator ====================

def _calculate_subscription_data(user, data):
    from .models import PlanConfig, PanelFeature
    config = PlanConfig.get_config()

    is_trial = bool(data.get('is_trial', False))
    selected_features = data.get('selected_features', [])

    if is_trial:
        if user.has_used_trial:
            return {'error': 'فروشگاه تستی قبلاً استفاده شده است.'}
        if not config.trial_shop_enabled:
            return {'error': 'فروشگاه تستی غیرفعال است.'}

        trial_feature = PanelFeature.objects.filter(key='trial_shop').first()
        trial_price = trial_feature.price if trial_feature else 0

        all_keys = list(PanelFeature.objects.filter(
            is_visible=True, parent__isnull=True
        ).exclude(key='trial_shop').values_list('key', flat=True))

        discount = calculate_panel_discount(user, trial_price) if trial_price > 0 else {'amount': 0}
        discount_amount = discount.get('amount', 0)
        final_price = max(0, trial_price - discount_amount)

        return {
            'is_trial': True,
            'num_shops': 1,
            'num_products': config.trial_shop_products,
            'selected_features': all_keys,
            'total_price': trial_price,
            'discount_amount': discount_amount,
            'final_price': final_price,
            'discount_description': discount.get('description', ''),
            'discount_type': discount.get('type', 'none'),
        }

    try:
        num_shops = int(data.get('num_shops', 1))
        num_products = int(data.get('num_products', config.min_products))
    except (ValueError, TypeError):
        return {'error': 'مقادیر نامعتبر.'}

    num_shops = max(1, min(config.max_shops, num_shops))
    num_products = max(config.min_products, min(config.max_products, num_products))
    num_products = ((num_products + config.product_step - 1) // config.product_step) * config.product_step

    valid_features = PanelFeature.objects.filter(is_visible=True)
    valid_keys = set(valid_features.values_list('key', flat=True))
    selected_features = [k for k in selected_features if k in valid_keys]

    shops_cost = num_shops * config.price_per_shop
    products_cost = (num_products // 10) * config.price_per_10_products
    features_cost = sum(
        f.price for f in valid_features if f.key in selected_features
    )
    total = shops_cost + products_cost + features_cost

    discount = calculate_panel_discount(user, total)
    discount_amount = discount.get('amount', 0)
    final_price = max(0, total - discount_amount)

    return {
        'is_trial': False,
        'num_shops': num_shops,
        'num_products': num_products,
        'selected_features': selected_features,
        'total_price': total,
        'discount_amount': discount_amount,
        'final_price': final_price,
        'discount_description': discount.get('description', ''),
        'discount_type': discount.get('type', 'none'),
    }


@extend_schema(description='محاسبه قیمت اشتراک')
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def subscription_calculate(request):
    result = _calculate_subscription_data(request.user, request.data)
    if 'error' in result:
        return Response({'error': result['error']}, status=status.HTTP_400_BAD_REQUEST)
    return Response(result)


@extend_schema(description='خرید اشتراک پنل')
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def subscription_purchase(request):
    from .models import UserSubscription
    from .serializers import UserSubscriptionSerializer
    from django.db import transaction
    from datetime import timedelta

    if not request.data.get('terms_accepted'):
        return Response({'error': 'پذیرش قوانین الزامی است.'}, status=status.HTTP_400_BAD_REQUEST)

    result = _calculate_subscription_data(request.user, request.data)
    if 'error' in result:
        return Response({'error': result['error']}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        existing = UserSubscription.objects.filter(user=request.user, is_active=True).first()
        if existing and not existing.is_expired:
            return Response({'error': 'شما اشتراک فعال دارید.'}, status=status.HTTP_409_CONFLICT)

        sub = UserSubscription.objects.create(
            user=request.user,
            is_trial=result['is_trial'],
            num_shops=result['num_shops'],
            num_products=result['num_products'],
            selected_features=result['selected_features'],
            total_price=result['total_price'],
            discount_amount=result['discount_amount'],
            final_price=result['final_price'],
            terms_accepted=True,
            terms_accepted_at=timezone.now(),
            payment_status='pending',
        )

        if result['final_price'] == 0:
            sub.is_active = True
            sub.activated_at = timezone.now()
            sub.expires_at = timezone.now() + timedelta(hours=24 if result['is_trial'] else 30 * 24)
            sub.payment_status = 'paid'
            sub.save()

            if result['is_trial']:
                request.user.has_used_trial = True
                request.user.save(update_fields=['has_used_trial'])

            _apply_subscription_effects(request.user, sub, result)

            return Response({
                'message': 'اشتراک با موفقیت فعال شد.',
                'subscription': UserSubscriptionSerializer(sub).data,
            }, status=status.HTTP_201_CREATED)

        return Response({
            'message': 'لطفاً به درگاه پرداخت هدایت شوید.',
            'subscription': UserSubscriptionSerializer(sub).data,
            'requires_payment': True,
            'final_price': result['final_price'],
        }, status=status.HTTP_201_CREATED)


def _apply_subscription_effects(user, sub, result):
    from .models import Wallet, Referral

    if result.get('discount_type') == 'first_purchase':
        user.has_used_first_discount = True
        user.save(update_fields=['has_used_first_discount'])

    if result.get('discount_type') == 'credit' and result.get('discount_amount', 0) > 0:
        wallet, _ = Wallet.objects.get_or_create(user=user)
        wallet.panel_credit = max(0, wallet.panel_credit - result['discount_amount'])
        wallet.save(update_fields=['panel_credit'])

    if result.get('is_trial'):
        from apps.shops.models import Shop
        from datetime import timedelta
        Shop.objects.create(
            owner=user,
            name='فروشگاه تستی',
            slug=f'trial-{user.id}-{int(timezone.now().timestamp())}',
            is_trial=True,
            trial_expires_at=timezone.now() + timedelta(hours=24),
            is_active=True,
        )

    if user.referred_by:
        referral = Referral.objects.filter(referred=user, is_paid=False).first()
        if referral:
            referrer = referral.referrer
            reward = 300000 if referrer.is_featured_referrer else 100000
            referrer_wallet, _ = Wallet.objects.get_or_create(user=referrer)
            referrer_wallet.panel_credit = (referrer_wallet.panel_credit or 0) + reward
            referrer_wallet.save(update_fields=['panel_credit'])

            referral.is_paid = True
            referral.paid_at = timezone.now()
            referral.reward_amount = reward
            import jdatetime
            today = timezone.now().date()
            j = jdatetime.date.fromgregorian(date=today)
            referral.reward_month = f'{j.year:04d}-{j.month:02d}'
            referral.save()

            from .models import Notification
            Notification.create_notif(
                user=referrer,
                title='🎉 پاداش معرفی',
                message=f'کاربر {user.phone} با کد معرف شما پنل خرید کرد. {reward:,} تومان اعتبار شارژ پنل شما افزایش یافت.',
                notif_type='system',
            )


@extend_schema(description='اطلاعات اشتراک فعلی')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def subscription_me(request):
    from .models import UserSubscription
    from .serializers import UserSubscriptionSerializer
    sub = UserSubscription.objects.filter(user=request.user).order_by('-created_at').first()
    if not sub:
        return Response({'has_subscription': False})
    return Response({
        'has_subscription': True,
        'subscription': UserSubscriptionSerializer(sub).data,
    })


# ==================== Panel Features (قابلیت‌های پنل) ====================

@extend_schema(description='دریافت درخت قابلیت‌های پنل (همه)')
@api_view(['GET'])
@permission_classes([AllowAny])
def panel_features_tree(request):
    """درخت قابلیت‌های پنل (فقط قابل نمایش)"""
    from .models import PanelFeature
    return Response({'tree': PanelFeature.get_tree()})


@extend_schema(description='لیست کامل قابلیت‌های پنل (فقط owner)')
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def panel_features_list(request):
    """لیست کامل قابلیت‌ها (برای مدیریت — فقط owner)"""
    if not request.user.is_owner:
        return Response({'error': 'فقط مدیر'}, status=status.HTTP_403_FORBIDDEN)

    from .models import PanelFeature
    from .serializers import PanelFeatureSerializer

    features = PanelFeature.objects.all().order_by('parent_id', 'order')
    return Response(PanelFeatureSerializer(features, many=True).data)


@extend_schema(description='تغییر قابلیت پنل (فقط owner)')
@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def panel_feature_update(request, feature_id):
    """تغییر label/price/is_visible/order/icon/description"""
    if not request.user.is_owner:
        return Response({'error': 'فقط مدیر'}, status=status.HTTP_403_FORBIDDEN)

    from .models import PanelFeature
    from .serializers import PanelFeatureSerializer

    try:
        feature = PanelFeature.objects.get(id=feature_id)
    except PanelFeature.DoesNotExist:
        return Response({'error': 'قابلیت یافت نشد'}, status=status.HTTP_404_NOT_FOUND)

    serializer = PanelFeatureSerializer(feature, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)




def _expire_trial_shops_for_user(user):
    """غیرفعال‌سازی فروشگاه‌های تستی منقضی این کاربر (بعد از لاگین)"""
    from apps.shops.models import Shop
    Shop.objects.filter(
        owner=user,
        is_trial=True,
        trial_expires_at__lt=timezone.now(),
        is_active=True,
    ).update(is_active=False)


# ==================== Subscription Limit Check ====================

def _check_subscription_limit(user, limit_type='shop'):
    """چک کن کاربر می‌تونه فروشگاه/محصول جدید بسازه (بر اساس اشتراک فعال)"""
    from .models import UserSubscription
    from apps.shops.models import Shop, Product

    sub = UserSubscription.objects.filter(user=user, is_active=True).first()
    if not sub:
        return {'allowed': False, 'reason': 'اشتراک فعال ندارید. لطفاً پنل خریداری کنید.'}
    if sub.is_expired:
        return {'allowed': False, 'reason': 'اشتراک شما منقضی شده است. لطفاً تمدید کنید.'}

    if limit_type == 'shop':
        count = Shop.objects.filter(owner=user, is_active=True).count()
        if count >= sub.num_shops:
            return {'allowed': False, 'reason': f'حداکثر {sub.num_shops} فروشگاه مجاز است.'}
    elif limit_type == 'product':
        count = Product.objects.filter(shop__owner=user, is_deleted=False).count()
        if count >= sub.num_products:
            return {'allowed': False, 'reason': f'حداکثر {sub.num_products} محصول مجاز است.'}

    return {'allowed': True}
