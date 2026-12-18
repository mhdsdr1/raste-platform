import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Wallet, ArrowRight, Gift, TrendingUp, Receipt } from 'lucide-react';
import api from '../services/api';
import { toast } from 'sonner';
import useAuthStore from '../store/authStore';
import { fadeIn } from '../utils/animations';

export default function WalletPage() {
  const { user, isAuthenticated } = useAuthStore();
  const navigate = useNavigate();
  const [wallet, setWallet] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [panelInfo, setPanelInfo] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) { navigate('/auth'); return; }
    fetchData();
  }, [isAuthenticated]);

  const fetchData = async () => {
    try {
      const [wRes, tRes, pRes] = await Promise.all([
        api.get('/users/wallet/'),
        api.get('/users/wallet/transactions/'),
        api.get('/users/panel-credit/'),
      ]);
      setWallet(wRes.data);
      setTransactions(tRes.data?.results || tRes.data || []);
      setPanelInfo(pRes.data);
    } catch (err) {
      toast.error('خطا در دریافت اطلاعات کیف پول');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#fdf2f8]">
        <div className="w-12 h-12 border-4 border-pink-200 border-t-pink-600 rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <motion.div {...fadeIn} className="min-h-screen bg-[#fdf2f8] p-4">
      <div className="max-w-2xl mx-auto">
        {/* هدر */}
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold gradient-text">💰 کیف پول</h1>
          <button onClick={() => navigate('/dashboard')} className="btn-secondary text-sm">
            بازگشت
          </button>
        </div>

        {/* کارت موجودی */}
        <div className="bg-gradient-to-l from-pink-500 to-fuchsia-600 rounded-2xl p-6 text-white shadow-lg mb-6">
          <div className="flex items-center gap-2 mb-2">
            <Wallet size={20} />
            <span className="text-sm opacity-90">موجودی کیف پول</span>
          </div>
          <div className="text-3xl font-black mb-4">
            {Number(wallet?.balance || 0).toLocaleString('fa-IR')}
            <span className="text-sm font-normal mr-1">تومان</span>
          </div>

          {/* اعتبار شارژ پنل */}
          <div className="bg-white/20 rounded-xl p-3 space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Gift size={18} />
                <span className="text-sm">اعتبار شارژ پنل (کل)</span>
              </div>
              <div className="text-lg font-bold">
                {Number(panelInfo?.panel_credit || 0).toLocaleString('fa-IR')}
                <span className="text-xs font-normal mr-1">تومان</span>
              </div>
            </div>
            <div className="flex items-center justify-between text-xs border-t border-white/20 pt-2">
              <span className="opacity-90">قابل برداشت این ماه</span>
              <span className="font-bold">{Number(panelInfo?.available_this_month || 0).toLocaleString('fa-IR')} تومان</span>
            </div>
            {panelInfo?.surplus > 0 && (
              <div className="flex items-center justify-between text-xs">
                <span className="opacity-90">مازاد (ذخیره برای ماه بعد)</span>
                <span className="font-bold text-yellow-200">{Number(panelInfo.surplus).toLocaleString('fa-IR')} تومان</span>
              </div>
            )}
          </div>
        </div>

        {/* تراکنش‌ها */}
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <Receipt size={18} className="text-pink-600" />
            <h2 className="font-bold text-gray-700">تراکنش‌های اخیر</h2>
          </div>

          {transactions.length === 0 ? (
            <div className="text-center text-gray-400 py-8 text-sm">
              هنوز تراکنشی ثبت نشده است.
            </div>
          ) : (
            <div className="space-y-2">
              {transactions.slice(0, 20).map((tx) => (
                <div key={tx.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-xl">
                  <div>
                    <div className="text-sm font-bold text-gray-700">{tx.type_display || tx.transaction_type}</div>
                    <div className="text-xs text-gray-500">{tx.description}</div>
                  </div>
                  <div className={`text-sm font-bold ${Number(tx.amount) > 0 ? 'text-green-600' : 'text-red-600'}`}>
                    {Number(tx.amount) > 0 ? '+' : ''}{Number(tx.amount).toLocaleString('fa-IR')}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}
