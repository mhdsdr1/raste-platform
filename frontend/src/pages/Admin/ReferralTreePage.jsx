import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Tree, TreeNode } from 'react-organizational-chart';
import { User, Star, Phone, Users, Gift, X, CreditCard, Calendar, CheckCircle2, XCircle, MapPin, Heart, Cake, LayoutDashboard } from 'lucide-react';
import api from '../../services/api';
import { toast } from 'sonner';
import useAuthStore from '../../store/authStore';
import { fadeIn } from '../../utils/animations';

const GENDER_LABELS = { male: 'مرد', female: 'زن', other: 'سایر' };
const MARITAL_LABELS = { single: 'مجرد', married: 'متاهل' };

export default function ReferralTreePage() {
  const { user, isAuthenticated, impersonate, stopImpersonate } = useAuthStore();
  const navigate = useNavigate();
  const [tree, setTree] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    if (!isAuthenticated) { navigate('/auth'); return; }
    if (!user?.is_owner) { navigate('/'); return; }
    fetchTree();
  }, [isAuthenticated, user]);

  const fetchTree = async () => {
    try {
      const res = await api.get('/users/referral-tree/');
      setTree(res.data.roots || []);
    } catch (err) {
      toast.error(err.response?.data?.error || 'خطا در دریافت چارت');
    } finally {
      setLoading(false);
    }
  };

  // ===== گره =====
  const NodeBox = ({ node, isRoot = false }) => {
    const special = isRoot || node.is_featured;
    return (
      <div
        onClick={() => setSelected(node)}
        className={`relative cursor-pointer rounded-xl px-3 py-2 text-center transition-all duration-200 hover:scale-105 hover:shadow-lg group inline-block ${
          special
            ? 'bg-gradient-to-br from-pink-500 to-fuchsia-600 text-white shadow-md min-w-[120px]'
            : 'bg-white border border-pink-200 text-gray-700 shadow-sm min-w-[110px]'
        }`}
      >
        {node.is_featured && (
          <Star size={12} className="absolute -top-1.5 -right-1.5 text-yellow-300" fill="currentColor" />
        )}
        <div className="text-xs font-bold truncate max-w-[120px]">
          {node.name || node.phone}
        </div>
        {!isRoot && node.is_paid && (
          <div className={`text-[9px] mt-0.5 ${special ? 'text-green-100' : 'text-green-600'}`}>
            ✅ خرید کرده
          </div>
        )}

        {/* Tooltip */}
        <div className={`pointer-events-none absolute ${isRoot ? 'top-full mt-2' : 'bottom-full mb-2'} left-1/2 -translate-x-1/2 opacity-0 group-hover:opacity-100 transition-opacity duration-200 z-30`}>
          <div className="bg-gray-900 text-white text-[11px] font-medium rounded-lg px-2.5 py-1.5 shadow-2xl whitespace-nowrap text-center">
            <div dir="ltr" className="font-bold">{node.phone}</div>
            {node.national_id && <div dir="ltr" className="text-gray-100">{node.national_id}</div>}
          </div>
        </div>
      </div>
    );
  };

  // ===== شاخه بازگشتی (با کتابخانه) =====
  const renderTreeNode = (node, isRoot = false) => (
    <TreeNode
      key={node.id}
      label={<NodeBox node={node} isRoot={isRoot} />}
    >
      {(node.children || []).map((child) => renderTreeNode(child))}
    </TreeNode>
  );

  // ===== مودال جزئیات =====
  const DetailModal = ({ node, onClose }) => {
    const special = node.is_featured;
    return (
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4"
        onClick={onClose}
      >
        <motion.div
          initial={{ scale: 0.9, y: 20 }}
          animate={{ scale: 1, y: 0 }}
          exit={{ scale: 0.9, y: 20 }}
          onClick={(e) => e.stopPropagation()}
          className="bg-white rounded-2xl shadow-2xl w-full max-w-sm overflow-hidden"
        >
          {/* هدر */}
          <div className={`p-4 text-white relative ${special ? 'bg-gradient-to-l from-pink-500 to-fuchsia-600' : 'bg-gradient-to-l from-purple-500 to-indigo-600'}`}>
            <button
              onClick={onClose}
              className="absolute top-3 left-3 p-1 rounded-full bg-white/20 hover:bg-white/30"
            >
              <X size={16} />
            </button>
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-full bg-white/20 flex items-center justify-center">
                <User size={24} />
              </div>
              <div>
                <div className="font-bold text-lg">{node.name || node.phone}</div>
                {node.is_featured && (
                  <span className="text-xs bg-yellow-400 text-yellow-900 px-2 py-0.5 rounded-full inline-flex items-center gap-1 mt-1">
                    <Star size={10} fill="currentColor" /> کاربر ویژه
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* بدنه */}
          <div className="p-4 space-y-3 text-sm max-h-[60vh] overflow-y-auto">

            {/* دکمه داشبورد — بالا-چپ */}
            <div className="flex justify-start">
              <button
                onClick={async () => {
                  try {
                    await impersonate(node.id);
                    onClose();
                    navigate('/dashboard');
                  } catch (err) {
                    toast.error(err.response?.data?.error || 'خطا در ورود به داشبورد');
                  }
                }}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gradient-to-l from-purple-500 to-indigo-600 text-white font-bold text-[11px] hover:opacity-90 transition-opacity"
              >
                <LayoutDashboard size={13} />
                ورود به داشبورد
              </button>
            </div>
            <div className="flex items-center gap-2 text-gray-600">
              <Phone size={16} className="text-pink-500" />
              <span dir="ltr">{node.phone}</span>
            </div>

            {node.national_id && (
              <div className="flex items-center gap-2 text-gray-600">
                <CreditCard size={16} className="text-pink-500" />
                <span dir="ltr">{node.national_id}</span>
              </div>
            )}

            {node.gender && (
              <div className="flex items-center gap-2 text-gray-600">
                <User size={16} className="text-pink-500" />
                <span>جنسیت: {GENDER_LABELS[node.gender] || node.gender}</span>
              </div>
            )}

            {node.marital_status && (
              <div className="flex items-center gap-2 text-gray-600">
                <Heart size={16} className="text-pink-500" />
                <span>وضعیت تاهل: {MARITAL_LABELS[node.marital_status] || node.marital_status}</span>
              </div>
            )}

            {node.birth_date && (
              <div className="flex items-center gap-2 text-gray-600">
                <Cake size={16} className="text-pink-500" />
                <span>تاریخ تولد: {new Date(node.birth_date).toLocaleDateString('fa-IR')}</span>
              </div>
            )}

            {node.city && (
              <div className="flex items-center gap-2 text-gray-600">
                <MapPin size={16} className="text-pink-500" />
                <span>شهر: {node.city}</span>
              </div>
            )}

            <div className="flex items-center gap-2 text-gray-600">
              <Users size={16} className="text-pink-500" />
              <span>{node.total_referrals || 0} نفر معرفی</span>
            </div>

            {node.total_reward > 0 && (
              <div className="flex items-center gap-2 text-green-600">
                <Gift size={16} />
                <span>{Number(node.total_reward).toLocaleString()} تومان پاداش</span>
              </div>
            )}

            {node.joined_at && (
              <div className="flex items-center gap-2 text-gray-500 text-xs">
                <Calendar size={14} />
                <span>تاریخ عضویت: {new Date(node.joined_at).toLocaleDateString('fa-IR')}</span>
              </div>
            )}

            {node.is_paid !== undefined && (
              <div className={`flex items-center gap-2 ${node.is_paid ? 'text-green-600' : 'text-gray-400'}`}>
                {node.is_paid ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                <span>{node.is_paid ? 'پنل خریده' : 'هنوز پنل نخریده'}</span>
              </div>
            )}
          </div>
        </motion.div>
      </motion.div>
    );
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#fdf2f8]">
        <div className="w-12 h-12 border-4 border-pink-200 border-t-pink-600 rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <motion.div {...fadeIn} className="min-h-screen bg-[#fdf2f8] p-4 overflow-x-auto">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold gradient-text">🌳 چارت کاربران</h1>
          <button onClick={() => navigate('/dashboard')} className="btn-secondary text-sm">
            بازگشت
          </button>
        </div>

        {tree.length === 0 ? (
          <div className="card text-center py-16 text-gray-400">
            هنوز هیچ معرفی ثبت نشده است.
          </div>
        ) : (
          <div className="bg-white/60 backdrop-blur rounded-2xl p-6 overflow-x-auto">
            <div className="flex justify-center" dir="ltr">
              <Tree
                lineWidth="2px"
                lineColor="#f9a8d4"
                lineBorderRadius="8px"
                nodePadding="10px"
              >
                {tree.map((root) => (
                  <TreeNode key={root.id} label={<NodeBox node={root} isRoot />}>
                    {(root.children || []).map((child) => renderTreeNode(child))}
                  </TreeNode>
                ))}
              </Tree>
            </div>
          </div>
        )}
      </div>

      <AnimatePresence>
        {selected && <DetailModal node={selected} onClose={() => setSelected(null)} />}
      </AnimatePresence>
    </motion.div>
  );
}
