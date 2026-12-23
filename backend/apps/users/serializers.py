from rest_framework import serializers
from . import models
Address = models.Address
Favorite = models.Favorite


class RequestOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)
    purpose = serializers.ChoiceField(
        choices=['register', 'login', 'order_confirm'],
        default='register'
    )


class VerifyOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)
    code = serializers.CharField(max_length=6)
    purpose = serializers.ChoiceField(
        choices=['register', 'login', 'order_confirm'],
        default='register'
    )
    user_type = serializers.ChoiceField(
        choices=['buyer', 'seller', 'courier', 'service_provider', 'hybrid'],
        default='buyer'
    )


class WalletSerializer(serializers.ModelSerializer):
    available_balance = serializers.IntegerField(read_only=True)
    user_phone = serializers.CharField(source='user.phone', read_only=True)
    
    class Meta:
        model = models.Wallet
        fields = ['id', 'user', 'user_phone', 'balance', 'frozen_balance', 'available_balance', 'panel_credit']


class WalletTransactionSerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)
    
    class Meta:
        model = models.WalletTransaction
        fields = ['id', 'wallet', 'transaction_type', 'type_display', 'amount', 'balance_after', 'description', 'reference_type', 'is_successful', 'created_at']


class ChargeWalletSerializer(serializers.Serializer):
    amount = serializers.IntegerField(min_value=10000, max_value=50000000)


class WithdrawSerializer(serializers.Serializer):
    amount = serializers.IntegerField(min_value=50000)
    card_number = serializers.CharField(max_length=16, required=False)

class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = ['id', 'title', 'receiver_name', 'receiver_phone', 'province', 'city', 'postal_code', 'full_address', 'is_default', 'created_at']
        read_only_fields = ['id', 'created_at']


class FavoriteSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(source='product.title', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=12, decimal_places=0, read_only=True)
    product_image = serializers.SerializerMethodField()
    shop_name = serializers.CharField(source='product.shop.name', read_only=True)
    product_id = serializers.IntegerField(source='product.id', read_only=True)
    
    def get_product_image(self, obj):
        if obj.product.images:
            try:
                first = obj.product.images[0] if isinstance(obj.product.images, list) else obj.product.images
                return first.get('url', '') if isinstance(first, dict) else str(first)
            except:
                return ''
        return ''
    
    class Meta:
        model = Favorite
        fields = ['id', 'product', 'product_id', 'product_title', 'product_price', 'product_image', 'shop_name', 'created_at']
        read_only_fields = ['id', 'created_at']

class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    user_type_display = serializers.CharField(source='get_user_type_display', read_only=True)
    
    def get_full_name(self, obj):
        return obj.get_full_name() or ''
    
    class Meta:
        model = models.User
        fields = [
            'id', 'phone', 'username', 'first_name', 'last_name', 'full_name',
            'email', 'national_id', 'user_type', 'user_type_display',
            'avatar', 'birthday', 'preferred_contact', 'subscription_plan',
            'is_active', 'is_blocked', 'created_at',
            'role', 'is_owner', 'is_admin', 'can_access_control',
            'admin_permissions',
            'can_hide_product', 'can_delete_product', 'can_restore_product',
            'can_hide_shop', 'can_restore_shop',
            'can_warn_user', 'can_ban_user', 'can_unban_user',
            'can_give_score', 'can_review_reports', 'can_view_logs', 'can_set_admin',
        ]
        read_only_fields = ['id', 'phone', 'user_type', 'created_at', 'is_active', 'is_blocked', 'role', 'is_owner', 'is_admin', 'can_access_control', 'admin_permissions', 'can_hide_product', 'can_delete_product', 'can_restore_product', 'can_hide_shop', 'can_restore_shop', 'can_warn_user', 'can_ban_user', 'can_unban_user', 'can_give_score', 'can_review_reports', 'can_view_logs', 'can_set_admin']

class NotificationSerializer(serializers.ModelSerializer):
    notif_type_display = serializers.CharField(source='get_notif_type_display', read_only=True)
    created_at_shamsi = serializers.SerializerMethodField()
    
    def get_created_at_shamsi(self, obj):
        try:
            import jdatetime
            jd = jdatetime.datetime.fromgregorian(datetime=obj.created_at)
            return f"{jd.year}/{jd.month:02d}/{jd.day:02d} {jd.hour:02d}:{jd.minute:02d}"
        except:
            return str(obj.created_at)
    
    class Meta:
        model = models.Notification
        fields = ['id', 'notif_type', 'notif_type_display', 'title', 'message', 'link', 'icon', 'is_read', 'created_at', 'created_at_shamsi']
        read_only_fields = ['id', 'created_at']


class CompleteProfileSerializer(serializers.Serializer):
    """تکمیل پروفایل بعد از ثبت‌نام خودکار"""
    national_id = serializers.CharField(max_length=10)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    referral_code = serializers.CharField(max_length=10, required=False, allow_blank=True)
    gender = serializers.ChoiceField(choices=['male', 'female', 'other'], required=False, allow_blank=True)
    marital_status = serializers.ChoiceField(choices=['single', 'married'], required=False, allow_blank=True)
    birth_date = serializers.DateField(required=False, allow_null=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)

    def validate_national_id(self, value):
        value = value.strip()
        if not value.isdigit() or len(value) != 10:
            raise serializers.ValidationError('کد ملی باید ۱۰ رقم باشد.')
        # چک‌سام کد ملی
        if value in ['0000000000', '1111111111', '2222222222', '3333333333',
                     '4444444444', '5555555555', '6666666666', '7777777777',
                     '8888888888', '9999999999']:
            raise serializers.ValidationError('کد ملی نامعتبر است.')
        check = int(value[9])
        s = sum(int(value[i]) * (10 - i) for i in range(9)) % 11
        if (s < 2 and check != s) or (s >= 2 and check != 11 - s):
            raise serializers.ValidationError('کد ملی نامعتبر است.')
        return value


# ==================== Plan Config Serializer ====================

class PlanConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.PlanConfig
        fields = [
            'trial_shop_enabled', 'trial_shop_days', 'trial_shop_products',
            'max_shops', 'price_per_shop',
            'min_products', 'max_products', 'product_step', 'price_per_10_products',
            'financial_features', 'updated_at',
        ]
        read_only_fields = ['updated_at']

    def validate_price_per_shop(self, value):
        if value < 0:
            raise serializers.ValidationError('قیمت نمی‌تواند منفی باشد.')
        return value

    def validate_price_per_10_products(self, value):
        if value < 0:
            raise serializers.ValidationError('قیمت نمی‌تواند منفی باشد.')
        return value

    def validate_financial_features(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('باید لیست باشد.')
        for item in value:
            if not isinstance(item, dict) or 'key' not in item or 'label' not in item or 'price' not in item:
                raise serializers.ValidationError('هر آیتم باید key, label, price داشته باشد.')
        return value


# ==================== Subscription Serializer ====================

class UserSubscriptionSerializer(serializers.ModelSerializer):
    is_expired = serializers.BooleanField(read_only=True)
    is_currently_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = models.UserSubscription
        fields = [
            'id', 'is_trial', 'num_shops', 'num_products', 'selected_features',
            'total_price', 'discount_amount', 'final_price',
            'is_active', 'activated_at', 'expires_at',
            'is_expired', 'is_currently_active',
            'payment_status', 'payment_reference',
            'terms_accepted', 'terms_accepted_at',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'total_price', 'discount_amount', 'final_price',
            'is_active', 'activated_at', 'expires_at',
            'payment_status', 'payment_reference',
            'terms_accepted', 'terms_accepted_at',
            'created_at', 'updated_at',
        ]
