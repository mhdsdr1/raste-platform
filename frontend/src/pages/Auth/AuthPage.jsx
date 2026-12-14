import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import { Phone, KeyRound, ArrowLeft, User, CreditCard, CheckCircle2 } from 'lucide-react';
import useAuthStore from '../../store/authStore';
import { authService } from '../../services/authService';
import { fadeIn, scaleIn } from '../../utils/animations';
import JalaliCalendar, { shamsiToGregorian, todayShamsi } from '../../components/JalaliCalendar';

// اعتبارسنجی کد ملی (چک‌سام)
function validateNationalId(val) {
  if (!val) return 'کد ملی الزامی است';
  if (!/^[0-9]{10}$/.test(val)) return 'کد ملی باید ۱۰ رقم باشد';
  if (/^(\d){9}$/.test(val)) return 'کد ملی نامعتبر است';
  let sum = 0;
  for (let i = 0; i < 9; i++) {
    sum += parseInt(val[i]) * (10 - i);
  }
  const remainder = sum % 11;
  const check = parseInt(val[9]);
  const isValid = (remainder < 2 && check === remainder) ||
                  (remainder >= 2 && check === 11 - remainder);
  if (!isValid) return 'کد ملی نامعتبر است';
  return '';
}

export default function AuthPage() {
  const [step, setStep] = useState('phone'); // phone | code | referral | profile | welcome
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [signupToken, setSignupToken] = useState('');
  const [loading, setLoading] = useState(false);

  // کد معرف
  const [hasReferral, setHasReferral] = useState(null); // null | true | false
  const [referralCode, setReferralCode] = useState('');

  // پروفایل
  const [showBirthCalendar, setShowBirthCalendar] = useState(false);
  const [birthShamsi, setBirthShamsi] = useState('');
  const [profile, setProfile] = useState({
    national_id: '',
    first_name: '',
    last_name: '',
    gender: '',
    marital_status: '',
    birth_date: '',
    city: '',
  });

  const navigate = useNavigate();
  const { login, completeProfile } = useAuthStore();

  // ===== مرحله ۱: ارسال OTP =====
  const handleSendOTP = async () => {
    if (loading) return;
    if (phone.length !== 11 || !phone.startsWith('09')) {
      toast.error('شماره تلفن نامعتبر است');
      return;
    }
    setLoading(true);
    try {
      await authService.requestOTP(phone);
      setStep('code');
      toast.success('کد تأیید ارسال شد 📩');
    } catch (error) {
      toast.error(error.response?.data?.error || 'خطا در ارسال کد');
    } finally {
      setLoading(false);
    }
  };

  // ===== مرحله ۲: تأیید OTP =====
  const handleVerify = async () => {
    if (loading) return;
    if (code.length < 5) {
      toast.error('کد را کامل وارد کنید');
      return;
    }
    setLoading(true);
    try {
      const result = await login(phone, code);
      if (result.is_new_user) {
        setSignupToken(result.signup_token);
        setStep('referral');
      } else {
        toast.success(`${result.user?.first_name || ''} عزیز خوش آمدی 👋`);
        navigate('/');
      }
    } catch (error) {
      toast.error(error.response?.data?.error || 'کد اشتباه است');
    } finally {
      setLoading(false);
    }
  };

  // ===== مرحله ۳: کد معرف =====
  const handleReferralChoice = (has) => {
    setHasReferral(has);
    if (has) {
      // کادر کد معرف باز می‌شه — منتظر تایید
    } else {
      setStep('profile');
    }
  };

  const handleReferralSubmit = () => {
    setStep('profile');
  };

  // ===== مرحله ۴: تکمیل پروفایل =====
  const handleCompleteProfile = async () => {
    const nidError = validateNationalId(profile.national_id);
    if (nidError) {
      toast.error(nidError);
      return;
    }
    if (!profile.first_name || !profile.last_name) {
      toast.error('نام و نام خانوادگی الزامی است');
      return;
    }
    setLoading(true);
    try {
      const data = {
        ...profile,
        referral_code: hasReferral ? referralCode : '',
      };
      const result = await completeProfile(data, signupToken);
      toast.success(result.message || 'خوش آمدید 🎉');
      navigate('/');
    } catch (error) {
      toast.error(error.response?.data?.error || 'خطا در ثبت پروفایل');
    } finally {
      setLoading(false);
    }
  };

  const renderStep = () => {
    // ===== مرحله شماره =====
    if (step === 'phone') {
      return (
        <motion.div {...fadeIn}>
          <h2 className="text-lg font-bold text-center mb-2 text-gray-700 leading-relaxed">
            با شماره همراهی که متعلق به کد ملی شماست وارد شوید
          </h2>

          <div className="mb-6">
            <label className="block text-sm text-gray-600 mb-2 font-medium">شماره همراه</label>
            <div className="relative">
              <Phone className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400" size={20} />
              <input
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value.replace(/\D/g, '').slice(0, 11))}
                placeholder="۰۹۱۲۳۴۵۶۷۸۹"
                className="input-field pr-12 text-center text-lg tracking-widest font-mono"
                dir="ltr"
              />
            </div>
          </div>

          <button
            onClick={handleSendOTP}
            disabled={loading}
            className="w-full py-4 rounded-2xl font-bold text-white text-lg transition-all duration-300 relative overflow-hidden group disabled:opacity-60"
            style={{
              background: 'linear-gradient(135deg, #ec4899 0%, #f472b6 50%, #db2777 100%)',
              boxShadow: '0 10px 30px -5px rgba(236,72,153,0.5)',
            }}
          >
            <span className="absolute inset-0 bg-white/20 opacity-0 group-hover:opacity-100 transition-opacity duration-300" />
            <span className="relative flex items-center justify-center gap-2">
              {loading ? (
                <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                'دریافت کد تأیید'
              )}
            </span>
          </button>
        </motion.div>
      );
    }

    // ===== مرحله کد =====
    if (step === 'code') {
      return (
        <motion.div {...fadeIn}>
          <div className="text-center mb-6 p-4 bg-gray-50 rounded-xl">
            <p className="text-sm text-gray-500 mb-1">کد به این شماره ارسال شد</p>
            <p className="text-lg font-bold text-gray-700" dir="ltr">{phone}</p>
          </div>

          <div className="mb-6">
            <label className="block text-sm text-gray-600 mb-2 font-medium">کد تأیید ۵ رقمی</label>
            <div className="relative">
              <KeyRound className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400" size={20} />
              <input
                type="text"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 5))}
                placeholder="-----"
                className="input-field pr-12 text-center text-2xl tracking-[0.5em] font-mono"
                dir="ltr"
                autoFocus
              />
            </div>
          </div>

          <button
            onClick={handleVerify}
            disabled={loading}
            className="btn-primary w-full flex items-center justify-center gap-2 mb-4"
          >
            {loading ? (
              <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              '✅ تأیید و ادامه'
            )}
          </button>

          <button
            onClick={() => { setStep('phone'); setCode(''); }}
            className="btn-secondary w-full flex items-center justify-center gap-2"
          >
            <ArrowLeft size={18} />
            اصلاح شماره
          </button>
        </motion.div>
      );
    }

    // ===== مرحله کد معرف =====
    if (step === 'referral') {
      return (
        <motion.div {...fadeIn}>
          <h2 className="text-xl font-bold text-center mb-2">کد معرف دارید؟</h2>
          <p className="text-center text-gray-500 text-sm mb-6">
            اگر توسط یکی از دوستان معرفی شده‌اید، کد معرف او را وارد کنید
          </p>

          <div className="grid grid-cols-2 gap-3 mb-6">
            <button
              onClick={() => handleReferralChoice(true)}
              className={`p-4 rounded-xl font-bold transition-all ${
                hasReferral === true
                  ? 'bg-primary-100 text-primary-700 border-2 border-primary-500'
                  : 'bg-gray-50 text-gray-600 border-2 border-transparent hover:bg-gray-100'
              }`}
            >
              ✅ دارم
            </button>
            <button
              onClick={() => handleReferralChoice(false)}
              className={`p-4 rounded-xl font-bold transition-all ${
                hasReferral === false
                  ? 'bg-primary-100 text-primary-700 border-2 border-primary-500'
                  : 'bg-gray-50 text-gray-600 border-2 border-transparent hover:bg-gray-100'
              }`}
            >
              ❌ ندارم
            </button>
          </div>

          {hasReferral === true && (
            <motion.div {...fadeIn}>
              <div className="mb-4">
                <label className="block text-sm text-gray-600 mb-2 font-medium">کد معرف</label>
                <div className="relative">
                  <CreditCard className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400" size={20} />
                  <input
                    type="text"
                    value={referralCode}
                    onChange={(e) => setReferralCode(e.target.value.replace(/\D/g, '').slice(0, 10))}
                    placeholder="کد ملی معرف"
                    className="input-field pr-12 text-center font-mono"
                    dir="ltr"
                  />
                </div>
              </div>
              <button
                onClick={handleReferralSubmit}
                disabled={referralCode.length !== 10}
                className="btn-primary w-full"
              >
                ادامه
              </button>
            </motion.div>
          )}
        </motion.div>
      );
    }

    // ===== مرحله پروفایل =====
    if (step === 'profile') {
      return (
        <motion.div {...fadeIn}>
          <div className="flex items-center gap-2 mb-2">
            <User className="text-primary-600" size={24} />
            <h2 className="text-xl font-bold">تکمیل پروفایل</h2>
          </div>
          <p className="text-gray-500 text-sm mb-6">
            برای ادامه، اطلاعات هویتی خود را وارد کنید
          </p>

          <div className="space-y-4 mb-6">
            <div>
              <label className="block text-sm text-gray-600 mb-2 font-medium">کد ملی *</label>
              <input
                type="text"
                value={profile.national_id}
                onChange={(e) => setProfile({ ...profile, national_id: e.target.value.replace(/\D/g, '').slice(0, 10) })}
                placeholder="۱۰ رقم"
                className={`input-field text-center font-mono ${
                  profile.national_id.length === 10 && validateNationalId(profile.national_id)
                    ? 'border-red-400'
                    : ''
                }`}
                dir="ltr"
              />
              {profile.national_id.length === 10 && validateNationalId(profile.national_id) && (
                <p className="text-red-500 text-xs mt-1">{validateNationalId(profile.national_id)}</p>
              )}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm text-gray-600 mb-2 font-medium">نام *</label>
                <input
                  type="text"
                  value={profile.first_name}
                  onChange={(e) => setProfile({ ...profile, first_name: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="block text-sm text-gray-600 mb-2 font-medium">نام خانوادگی *</label>
                <input
                  type="text"
                  value={profile.last_name}
                  onChange={(e) => setProfile({ ...profile, last_name: e.target.value })}
                  className="input-field"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm text-gray-600 mb-2 font-medium">جنسیت (اختیاری)</label>
                <select
                  value={profile.gender}
                  onChange={(e) => setProfile({ ...profile, gender: e.target.value })}
                  className="input-field"
                >
                  <option value="">—</option>
                  <option value="male">مرد</option>
                  <option value="female">زن</option>
                  <option value="other">سایر</option>
                </select>
              </div>
              <div>
                <label className="block text-sm text-gray-600 mb-2 font-medium">وضعیت تاهل (اختیاری)</label>
                <select
                  value={profile.marital_status}
                  onChange={(e) => setProfile({ ...profile, marital_status: e.target.value })}
                  className="input-field"
                >
                  <option value="">—</option>
                  <option value="single">مجرد</option>
                  <option value="married">متاهل</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm text-gray-600 mb-2 font-medium">شهر (اختیاری)</label>
              <input
                type="text"
                value={profile.city}
                onChange={(e) => setProfile({ ...profile, city: e.target.value })}
                placeholder="مثلاً تهران"
                className="input-field"
              />
            </div>

            <div className="relative">
              <label className="block text-sm text-gray-600 mb-2 font-medium">تاریخ تولد (اختیاری)</label>
              <button
                type="button"
                onClick={() => setShowBirthCalendar(!showBirthCalendar)}
                className="input-field w-full text-right flex items-center justify-between"
              >
                <span className={birthShamsi ? 'text-gray-800' : 'text-gray-400'}>
                  {birthShamsi || 'انتخاب تاریخ'}
                </span>
                <span className="text-gray-400">📅</span>
              </button>
              {showBirthCalendar && (
                <div className="absolute z-50 top-full mt-1 right-0 shadow-2xl">
                  <JalaliCalendar
                    value={birthShamsi}
                    onChange={(v) => {
                      setBirthShamsi(v);
                      setProfile({ ...profile, birth_date: shamsiToGregorian(v) });
                      setShowBirthCalendar(false);
                    }}
                    theme="pink"
                  />
                </div>
              )}
            </div>
          </div>

          <button
            onClick={handleCompleteProfile}
            disabled={loading}
            className="btn-primary w-full flex items-center justify-center gap-2"
          >
            {loading ? (
              <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              <>
                <CheckCircle2 size={20} />
                تکمیل و ورود
              </>
            )}
          </button>
        </motion.div>
      );
    }

    return null;
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-pink-50 via-white to-fuchsia-50 p-4">
      <motion.div {...scaleIn} className="w-full max-w-md">
        <div className="card">
          <div className="text-center mb-10">
            <motion.div
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 0.6, ease: 'easeOut' }}
              className="relative inline-block"
            >
              <div className="relative inline-block">
                <svg viewBox="0 0 300 130" className="w-72 h-28 mx-auto">
                  <defs>
                    <linearGradient id="inkGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" stopColor="#ec4899" />
                      <stop offset="50%" stopColor="#f472b6" />
                      <stop offset="100%" stopColor="#db2777" />
                    </linearGradient>
                    <filter id="brush" x="-10%" y="-10%" width="120%" height="120%">
                      <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="3" result="noise" />
                      <feDisplacementMap in="SourceGraphic" in2="noise" scale="2.5" xChannelSelector="R" yChannelSelector="G" />
                      <feGaussianBlur stdDeviation="0.3" />
                    </filter>
                  </defs>

                  <g filter="url(#brush)">
                    <text
                      x="150"
                      y="95"
                      textAnchor="middle"
                      fontFamily="'Lalezar', 'Vazirmatn', sans-serif"
                      fontSize="95"
                      fontWeight="900"
                      fill="url(#inkGrad)"
                      style={{ letterSpacing: '-2px' }}
                    >
                      راسته
                    </text>
                  </g>

                  {/* خط امضایی: فاصله از عنوان + تاب کوچک در انتهای چپ */}
                  <path
                    d="M 55 122 Q 150 132 235 122 C 250 122, 258 124, 262 130 C 258 126, 250 126, 238 126 Q 150 136 60 126"
                    stroke="url(#inkGrad)"
                    strokeWidth="3.5"
                    fill="none"
                    strokeLinecap="round"
                    filter="url(#brush)"
                    opacity="0.85"
                  />
                </svg>
              </div>
            </motion.div>
          </div>

          {renderStep()}
        </div>
      </motion.div>
    </div>
  );
}
