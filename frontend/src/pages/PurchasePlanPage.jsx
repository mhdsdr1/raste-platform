import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Store, Package, Wallet, X, Check, Gift, Info } from 'lucide-react';
import api from '../services/api';
import { toast } from 'sonner';
import useAuthStore from '../store/authStore';
import { fadeIn } from '../utils/animations';

const TERMS_TEXT = `با ثبت‌نام و استفاده از پلتفرم راسته، شما به‌عنوان فروشنده یا خریدار، اقرار می‌نمایید که تمامی قوانین و مقررات زیر را مطالعه کرده، درک نموده و به‌طور کامل پذیرفته‌اید. پلتفرم راسته صرفاً یک درگاه ارتباطی و بازاریابی برای معرفی محصولات و خدمات کسب‌وکارهای خُرد و مشاغل خانگی است و هیچ‌گونه دخالتی در معاملات، قیمت‌گذاری، کیفیت کالا یا خدمات ارائه‌شده ندارد. مسئولیت صحت اطلاعات، اصالت کالا، کیفیت خدمات، قیمت‌گذاری و انجام تعهدات میان خریدار و فروشنده، منحصراً بر عهده طرفین معامله است و راسته در این خصوص هیچ‌گونه مسئولیتی ندارد.

با تایید این قوانین، شما به مدیر سایت اجازه می‌دهید که هر فروشگاه و محصول شما را با توجه به صلاحدید خود و بدون نیاز به اطلاع قبلی، ویرایش، حذف یا غیرفعال نماید. پس از خرید پنل، وارد قسمت داشبورد شده و از طریق گزینه «فروشگاه‌های من» اقدام به ساخت فروشگاه و درج محصول نمایید. پنل خریداری‌شده تا پایان دوره اعتبار دارد و پس از آن باید تمدید شود. فروشگاه تستی فقط یک بار قابل استفاده است و پس از ۲۴ ساعت غیرفعال می‌شود و قابل تمدید نیست. تعداد فروشگاه و محصول انتخابی در طول دوره قابل تغییر نیست. در صورت عدم تمدید، اطلاعات فروشگاه‌ها حفظ می‌شود ولی غیرفعال می‌شود.

مسئولیت حقوقی و کیفری: هرگونه تخلف از سوی کاربران — اعم از کلاهبرداری، درج آگهی‌های خلاف واقع، محصولات غیرمجاز، محتوای ضد اخلاقی، ضد امنیتی، توهین‌آمیز، نقض حقوق مالکیت فکری یا هرگونه فعالیت غیرقانونی — بر عهده شخص خاطی است و راسته هیچ‌گونه مسئولیتی در قبال آن ندارد. در صورت وقوع تخلف، راسته موظف است اطلاعات کاربر خاطی را در اختیار مراجع قضایی و انتظامی قرار دهد و کاربر خاطی شخصاً مسئول پاسخگویی به مراجع قانونی خواهد بود. هرگونه سوءاستفاده از پنل، جعل هویت، یا نقض این قوانین منجر به مسدودسازی حساب کاربری و پیگرد قانونی خواهد شد.

تخفیف و پرداخت: تخفیف کد معرف فقط برای اولین خرید اعمال می‌شود و وجوه پرداختی غیرقابل بازگشت است. اعتبار شارژ پنل فقط برای خرید پنل قابل استفاده است و قابل برداشت نقدی نیست. راسته مجاز است در هر زمان قیمت‌ها و شرایط پنل را تغییر دهد.

حریم خصوصی و داده‌ها: اطلاعات شخصی کاربران (کد ملی، شماره همراه، آدرس) صرفاً برای ارائه خدمات پلتفرم استفاده می‌شود و در اختیار اشخاص ثالث قرار نمی‌گیرد، مگر به حکم مراجع قانونی.

تغییر قوانین: راسته مجاز است این قوانین را در هر زمان بدون اطلاع قبلی تغییر دهد. ادامه استفاده از پلتفرم به منزله پذیرش قوانین جدید است.

حل اختلاف: هرگونه اختلاف میان خریدار و فروشنده ابتدا از طریق پشتیبانی راسته پیگیری می‌شود و در صورت عدم حل، از طریق مراجع قانونی قابل پیگیری است. راسته در این خصوص صرفاً نقش میانجی را دارد.`;

export default function PurchasePlanPage() {
  const { user, isAuthenticated } = useAuthStore();
  const navigate = useNavigate();

  const [config, setConfig] = useState(null);
  const [panelTree, setPanelTree] = useState([]);
  const trialShopFeature = panelTree.find((f) => f.key === 'trial_shop');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  // انتخاب‌ها
  const [isTrial, setIsTrial] = useState(false);
  const [numShops, setNumShops] = useState(1);
  const [numProducts, setNumProducts] = useState(10);
  const [selectedFeatures, setSelectedFeatures] = useState([]);

  // قیمت
  const [pricing, setPricing] = useState({ total_price: 0, discount_amount: 0, final_price: 0 });

  // قوانین
  const [termsAccepted, setTermsAccepted] = useState(false);
  const [showTerms, setShowTerms] = useState(false);

  useEffect(() => {
    if (!isAuthenticated) { navigate('/auth'); return; }
    fetchConfig();
  }, [isAuthenticated]);

  const fetchConfig = async () => {
    try {
      const [configRes, treeRes] = await Promise.all([
        api.get('/users/plan-config/'),
        api.get('/users/panel-features/tree/'),
      ]);
      setConfig(configRes.data);
      setPanelTree(treeRes.data.tree || []);
    } catch {
      toast.error('خطا در دریافت تنظیمات');
    } finally {
      setLoading(false);
    }
  };

  // محاسبه خودکار قیمت
  useEffect(() => {
    if (!config || loading) return;
    const timer = setTimeout(() => {
      calculatePrice();
    }, 300);
    return () => clearTimeout(timer);
  }, [isTrial, numShops, numProducts, selectedFeatures, config]);

  const calculatePrice = async () => {
    try {
      const res = await api.post('/users/subscription/calculate/', {
        is_trial: isTrial,
        num_shops: numShops,
        num_products: numProducts,
        selected_features: selectedFeatures,
      });
      setPricing(res.data);
    } catch (err) {
      // ignore
    }
  };

  const toggleFeature = (key) => {
    setSelectedFeatures((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  };

  const handlePurchase = async () => {
    if (!termsAccepted) {
      toast.error('لطفاً قوانین را بپذیرید');
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.post('/users/subscription/purchase/', {
        is_trial: isTrial,
        num_shops: numShops,
        num_products: numProducts,
        selected_features: selectedFeatures,
        terms_accepted: true,
      });
      if (res.data.requires_payment) {
        toast.success('به درگاه پرداخت هدایت می‌شوید...');
        // TODO: redirect to payment gateway
      } else {
        toast.success(res.data.message || 'اشتراک فعال شد 🎉');
        navigate('/dashboard');
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'خطا در خرید');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#fdf2f8]">
        <div className="w-12 h-12 border-4 border-pink-200 border-t-pink-600 rounded-full animate-spin" />
      </div>
    );
  }

  const trialUsed = user?.has_used_trial;

  return (
    <motion.div {...fadeIn} className="min-h-screen bg-[#fdf2f8] p-4">
      <div className="max-w-lg mx-auto">
        {/* هدر */}
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold gradient-text">🚀 پنل خودت را بساز</h1>
          <div className="flex items-center gap-2">
            {user?.is_owner && (
              <button
                onClick={() => navigate('/admin/panel-features')}
                className="text-xs px-3 py-2 rounded-lg bg-purple-600 text-white hover:bg-purple-700 font-bold"
              >
                ⚙️ مدیریت پنل
              </button>
            )}
            <button onClick={() => navigate('/dashboard')} className="btn-secondary text-sm">
              بازگشت
            </button>
          </div>
        </div>

        <div className="card space-y-5">
          {/* گزینه ۱: فروشگاه تستی */}
          <div className={`rounded-xl p-4 border-2 transition-all ${isTrial ? 'border-pink-500 bg-pink-50' : 'border-gray-200'} ${trialUsed ? 'opacity-50' : ''}`}>
            <label className={`flex items-start gap-3 ${trialUsed ? 'cursor-not-allowed' : 'cursor-pointer'}`}>
              <input
                type="checkbox"
                checked={isTrial}
                onChange={(e) => setIsTrial(e.target.checked)}
                disabled={trialUsed}
                className="mt-1 w-4 h-4 accent-pink-600"
              />
              <div className="flex-1">
                <div className="font-bold text-gray-800 flex items-center gap-2 flex-wrap">
                  {trialShopFeature?.label || 'فروشگاه تستی'}
                  <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full">
                    {trialShopFeature?.price > 0 ? `${Number(trialShopFeature.price).toLocaleString('fa-IR')} تومان` : 'رایگان'}
                  </span>
                  <span className="text-xs text-gray-400">
                    ⏱ فعال به مدت {config?.trial_shop_days === 1 ? '۲۴ ساعت' : `${config?.trial_shop_days} روز`}
                    {trialUsed && ' • قبلاً استفاده شده'}
                  </span>
                </div>
                <p className="text-xs text-gray-500 mt-1">
                  ۱ فروشگاه با {config?.trial_shop_products} محصول + دسترسی کامل به داشبورد مالی
                </p>
              </div>
            </label>
          </div>

          {!isTrial && (
            <>
              {/* تعداد فروشگاه + محصول در یک خط */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="flex items-center gap-1.5 text-xs font-bold text-gray-700 mb-1.5">
                    <Store size={14} className="text-pink-500" />
                    تعداد فروشگاه
                  </label>
                  <input
                    type="number"
                    min="1"
                    max={config?.max_shops || 5}
                    value={numShops}
                    onChange={(e) => {
                      const v = Math.max(1, Math.min(config?.max_shops || 5, Number(e.target.value) || 1));
                      setNumShops(v);
                    }}
                    className="input-field text-center font-bold text-pink-600 text-lg !py-1.5"
                  />
                  <div className="text-[10px] text-gray-400 mt-1 text-center">
                    {Number(numShops * (config?.price_per_shop || 0)).toLocaleString('fa-IR')} تومان
                  </div>
                </div>

                <div>
                  <label className="flex items-center gap-1.5 text-xs font-bold text-gray-700 mb-1.5">
                    <Package size={14} className="text-pink-500" />
                    تعداد محصول
                  </label>
                  <input
                    type="number"
                    min={config?.min_products || 10}
                    max={config?.max_products || 100}
                    step={config?.product_step || 10}
                    value={numProducts}
                    onChange={(e) => {
                      let v = Number(e.target.value) || config?.min_products || 10;
                      v = Math.max(config?.min_products || 10, Math.min(config?.max_products || 100, v));
                      // گرد به گام
                      const step = config?.product_step || 10;
                      v = Math.round(v / step) * step;
                      setNumProducts(v);
                    }}
                    className="input-field text-center font-bold text-pink-600 text-lg !py-1.5"
                  />
                  <div className="text-[10px] text-gray-400 mt-1 text-center">
                    {Number(Math.floor(numProducts / 10) * (config?.price_per_10_products || 0)).toLocaleString('fa-IR')} تومان
                  </div>
                </div>
              </div>

              {/* گزینه ۴: قابلیت‌های PanelFeature (درختی) */}
              <div>
                <label className="flex items-center gap-2 text-sm font-bold text-gray-700 mb-2">
                  <Wallet size={16} className="text-pink-500" />
                  قابلیت‌های پنل
                </label>
                <div className="space-y-2">
                  {panelTree
                    .filter((feat) => feat.key !== 'trial_shop')
                    .map((root) => (
                      <div key={root.id} className="border border-gray-200 rounded-lg overflow-hidden">
                        {/* والد (عنوان + قیمت) */}
                        {root.children && root.children.length > 0 ? (
                          <>
                            <div className="bg-gray-100 px-3 py-2 flex items-center justify-between">
                              <span className="text-sm font-bold text-gray-700">{root.label}</span>
                              {root.price > 0 && (
                                <span className="text-xs text-gray-500">{Number(root.price).toLocaleString('fa-IR')} تومان</span>
                              )}
                            </div>
                            <div className="p-2 space-y-1.5">
                              {root.children.map((child) => (
                                <label key={child.id} className="flex items-center justify-between p-2 bg-gray-50 rounded-lg cursor-pointer hover:bg-gray-100">
                                  <div className="flex items-center gap-2">
                                    <input
                                      type="checkbox"
                                      checked={selectedFeatures.includes(child.key)}
                                      onChange={() => toggleFeature(child.key)}
                                      className="w-4 h-4 accent-pink-600"
                                    />
                                    <span className="text-sm text-gray-700">{child.label}</span>
                                  </div>
                                  <span className="text-xs text-gray-500">{Number(child.price).toLocaleString('fa-IR')} تومان</span>
                                </label>
                              ))}
                            </div>
                          </>
                        ) : (
                          <label className="flex items-center justify-between p-2 bg-gray-50 cursor-pointer hover:bg-gray-100">
                            <div className="flex items-center gap-2">
                              <input
                                type="checkbox"
                                checked={selectedFeatures.includes(root.key)}
                                onChange={() => toggleFeature(root.key)}
                                className="w-4 h-4 accent-pink-600"
                              />
                              <span className="text-sm text-gray-700">{root.label}</span>
                            </div>
                            <span className="text-xs text-gray-500">{Number(root.price).toLocaleString('fa-IR')} تومان</span>
                          </label>
                        )}
                      </div>
                    ))}
                </div>
              </div>
            </>
          )}

          {/* خط جداکننده + جمع کل */}
          <div className="border-t-2 border-dashed border-gray-300 pt-4 space-y-1">
            <div className="flex justify-between text-sm text-gray-600">
              <span>جمع کل</span>
              <span>{Number(pricing.total_price).toLocaleString('fa-IR')} تومان</span>
            </div>
            {pricing.discount_amount > 0 && (
              <div className="flex justify-between text-sm text-green-600">
                <span>تخفیف {pricing.discount_description && `(${pricing.discount_description})`}</span>
                <span>- {Number(pricing.discount_amount).toLocaleString('fa-IR')} تومان</span>
              </div>
            )}
            <div className="flex justify-between text-lg font-black text-pink-600 pt-2 border-t border-gray-200">
              <span>قابل پرداخت</span>
              <span>{Number(pricing.final_price).toLocaleString('fa-IR')} تومان</span>
            </div>
          </div>

          {/* قوانین — چک‌باکس + لینک */}
          <div className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              id="terms"
              checked={termsAccepted}
              onChange={(e) => setTermsAccepted(e.target.checked)}
              className="w-4 h-4 accent-pink-600"
            />
            <label htmlFor="terms" className="cursor-pointer text-gray-700">
              <button
                type="button"
                onClick={() => setShowTerms(true)}
                className="text-pink-600 hover:underline font-bold"
              >
                قوانین
              </button>
              {' '}را مطالعه کردم و پذیرفتم
            </label>
          </div>

          {/* دکمه ادامه */}
          <button
            onClick={handlePurchase}
            disabled={!termsAccepted || submitting}
            className="w-full py-3 rounded-xl font-bold text-white text-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            style={{
              background: 'linear-gradient(135deg, #ec4899 0%, #f472b6 50%, #db2777 100%)',
              boxShadow: '0 10px 30px -5px rgba(236,72,153,0.5)',
            }}
          >
            {submitting ? 'در حال پردازش...' : 'ادامه'}
          </button>
        </div>
      </div>

      {/* مودال قوانین */}
      <AnimatePresence>
        {showTerms && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4"
            onClick={() => setShowTerms(false)}
          >
            <motion.div
              initial={{ scale: 0.9, y: 20 }}
              animate={{ scale: 1, y: 0 }}
              exit={{ scale: 0.9, y: 20 }}
              onClick={(e) => e.stopPropagation()}
              className="bg-white rounded-2xl shadow-2xl w-full max-w-lg max-h-[85vh] flex flex-col"
            >
              {/* هدر مودال */}
              <div className="bg-gradient-to-l from-pink-500 to-fuchsia-600 p-4 rounded-t-2xl text-white flex items-center justify-between">
                <h2 className="font-bold text-lg">📜 قوانین و شرایط استفاده</h2>
                <button onClick={() => setShowTerms(false)} className="p-1 rounded-full bg-white/20 hover:bg-white/30">
                  <X size={18} />
                </button>
              </div>

              {/* متن قوانین */}
              <div className="p-4 overflow-y-auto text-sm text-gray-700 leading-relaxed whitespace-pre-line">
                {TERMS_TEXT}
              </div>

              {/* دکمه بستن */}
              <div className="p-4 border-t">
                <button
                  onClick={() => setShowTerms(false)}
                  className="w-full py-2.5 rounded-xl bg-gray-100 hover:bg-gray-200 text-gray-700 font-bold"
                >
                  بستن
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
