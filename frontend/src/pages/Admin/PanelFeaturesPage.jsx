import { useState, useEffect, useCallback, memo } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ChevronRight, ChevronDown, Save, Eye, EyeOff, Settings, Store, Package } from 'lucide-react';
import api from '../../services/api';
import { toast } from 'sonner';
import useAuthStore from '../../store/authStore';
import { fadeIn } from '../../utils/animations';

// ===== FeatureRow (جدا + memo → رفع خروج از کادر) =====
const FeatureRow = memo(function FeatureRow({
  feature, level = 0, expanded, toggle, editValues, saving, updateValue, saveFeature,
}) {
  const hasChildren = feature.children && feature.children.length > 0;
  const isOpen = expanded[feature.id] !== false;
  const vals = editValues[feature.id] || {};
  const isSaving = saving[feature.id];

  return (
    <div className={level > 0 ? 'mr-4 border-r-2 border-pink-100 pr-3' : ''}>
      <div className="flex items-center gap-2 p-3 bg-white rounded-xl mb-2 border border-gray-100 shadow-sm">
        {hasChildren ? (
          <button onClick={() => toggle(feature.id)} className="text-gray-400 hover:text-pink-600">
            {isOpen ? <ChevronDown size={18} /> : <ChevronRight size={18} />}
          </button>
        ) : (
          <span className="w-[18px]" />
        )}

        <input
          type="text"
          value={vals.label || ''}
          onChange={(e) => updateValue(feature.id, 'label', e.target.value)}
          className="flex-1 input-field !py-1.5 !text-sm font-bold"
          placeholder="عنوان"
        />

        {!hasChildren ? (
          <div className="flex items-center gap-1 w-32">
            <span className="text-gray-400 text-xs"> تومان</span>
            <input
              type="number"
              value={vals.price || 0}
              onChange={(e) => updateValue(feature.id, 'price', Number(e.target.value))}
              className="input-field !py-1.5 !text-sm text-center font-mono w-full"
              min="0"
            />
          </div>
        ) : (
          <span className="text-[10px] text-gray-400 w-32 text-center">قیمت از زیرشاخه‌ها</span>
        )}

        <button
          onClick={() => updateValue(feature.id, 'is_visible', !vals.is_visible)}
          className={`p-1.5 rounded-lg transition-all ${
            vals.is_visible ? 'bg-green-100 text-green-600' : 'bg-gray-100 text-gray-400'
          }`}
        >
          {vals.is_visible ? <Eye size={16} /> : <EyeOff size={16} />}
        </button>

        <button
          onClick={() => saveFeature(feature.id)}
          disabled={isSaving}
          className="p-1.5 rounded-lg bg-pink-600 text-white hover:bg-pink-700 disabled:opacity-50"
        >
          {isSaving ? (
            <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : (
            <Save size={16} />
          )}
        </button>
      </div>

      {hasChildren && isOpen && (
        <div className="mr-2">
          {feature.children.map((child) => (
            <FeatureRow
              key={child.id}
              feature={child}
              level={level + 1}
              expanded={expanded}
              toggle={toggle}
              editValues={editValues}
              saving={saving}
              updateValue={updateValue}
              saveFeature={saveFeature}
            />
          ))}
        </div>
      )}
    </div>
  );
});

export default function PanelFeaturesPage() {
  const { user, isAuthenticated } = useAuthStore();
  const navigate = useNavigate();

  const [features, setFeatures] = useState([]);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState({});
  const [saving, setSaving] = useState({});
  const [editValues, setEditValues] = useState({});
  const [config, setConfig] = useState(null);
  const [configSaving, setConfigSaving] = useState(false);

  useEffect(() => {
    if (!isAuthenticated) { navigate('/auth'); return; }
    if (!user?.is_owner) { navigate('/'); return; }
    fetchFeatures();
  }, [isAuthenticated, user]);

  const fetchFeatures = async () => {
    try {
      const [res, cfgRes] = await Promise.all([
        api.get('/users/panel-features/'),
        api.get('/users/plan-config/'),
      ]);
      setFeatures(res.data || []);
      setConfig(cfgRes.data);
      const vals = {};
      (res.data || []).forEach((f) => {
        vals[f.id] = { label: f.label, price: f.price, is_visible: f.is_visible, order: f.order };
      });
      setEditValues(vals);
    } catch {
      toast.error('خطا در دریافت قابلیت‌ها');
    } finally {
      setLoading(false);
    }
  };

  const toggle = useCallback((id) => setExpanded((prev) => ({ ...prev, [id]: !prev[id] })), []);

  const updateValue = useCallback((id, field, value) => {
    setEditValues((prev) => ({
      ...prev,
      [id]: { ...prev[id], [field]: value },
    }));
  }, []);

  const saveFeature = useCallback(async (id) => {
    setSaving((prev) => ({ ...prev, [id]: true }));
    try {
      // editValues[id] رو از state بگیر (نه closure)
      const vals = await new Promise((resolve) => {
        setEditValues((prev) => { resolve(prev[id]); return prev; });
      });
      await api.put(`/users/panel-features/${id}/`, vals);
      toast.success('ذخیره شد ✅');
    } catch (err) {
      toast.error(err.response?.data?.error || 'خطا در ذخیره');
    } finally {
      setSaving((prev) => ({ ...prev, [id]: false }));
    }
  }, []);

  const buildTree = (items) => {
    const map = {};
    const roots = [];
    items.forEach((f) => { map[f.id] = { ...f, children: [] }; });
    items.forEach((f) => {
      if (f.parent && map[f.parent]) {
        map[f.parent].children.push(map[f.id]);
      } else if (!f.parent) {
        roots.push(map[f.id]);
      }
    });
    return roots;
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#fdf2f8]">
        <div className="w-12 h-12 border-4 border-pink-200 border-t-pink-600 rounded-full animate-spin" />
      </div>
    );
  }

  const tree = buildTree(features);

  return (
    <motion.div {...fadeIn} className="min-h-screen bg-[#fdf2f8] p-4">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold gradient-text flex items-center gap-2">
            <Settings size={24} /> مدیریت قابلیت‌های پنل
          </h1>
          <button onClick={() => navigate('/purchase-plan')} className="btn-secondary text-sm">
            بازگشت
          </button>
        </div>

        <div className="text-xs text-gray-500 mb-4 p-3 bg-blue-50 rounded-xl">
          💡 هر قابلیت را می‌توانید ویرایش کنید: عنوان، قیمت، و نمایش/عدم نمایش. سپس دکمه ذخیره را بزنید.
        </div>

        {/* بخش PlanConfig (تعداد فروشگاه/محصول) */}
        {config && (
          <div className="mb-6 p-4 bg-white rounded-2xl border border-pink-100 shadow-sm space-y-3">
            <h2 className="font-bold text-gray-700 flex items-center gap-2">
              <Settings size={18} /> تنظیمات کلی (فروشگاه و محصول)
            </h2>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <div>
                <label className="text-xs text-gray-500 mb-1 block">حداکثر فروشگاه</label>
                <input
                  type="number"
                  value={config.max_shops}
                  onChange={(e) => setConfig({ ...config, max_shops: Number(e.target.value) })}
                  className="input-field !py-1.5 !text-sm text-center"
                />
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">قیمت هر فروشگاه</label>
                <input
                  type="number"
                  value={config.price_per_shop}
                  onChange={(e) => setConfig({ ...config, price_per_shop: Number(e.target.value) })}
                  className="input-field !py-1.5 !text-sm text-center"
                />
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">حداقل محصول</label>
                <input
                  type="number"
                  value={config.min_products}
                  onChange={(e) => setConfig({ ...config, min_products: Number(e.target.value) })}
                  className="input-field !py-1.5 !text-sm text-center"
                />
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">حداکثر محصول</label>
                <input
                  type="number"
                  value={config.max_products}
                  onChange={(e) => setConfig({ ...config, max_products: Number(e.target.value) })}
                  className="input-field !py-1.5 !text-sm text-center"
                />
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">گام محصول</label>
                <input
                  type="number"
                  value={config.product_step}
                  onChange={(e) => setConfig({ ...config, product_step: Number(e.target.value) })}
                  className="input-field !py-1.5 !text-sm text-center"
                />
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">قیمت هر ۱۰ محصول</label>
                <input
                  type="number"
                  value={config.price_per_10_products}
                  onChange={(e) => setConfig({ ...config, price_per_10_products: Number(e.target.value) })}
                  className="input-field !py-1.5 !text-sm text-center"
                />
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">مدت تست (روز)</label>
                <input
                  type="number"
                  value={config.trial_shop_days}
                  onChange={(e) => setConfig({ ...config, trial_shop_days: Math.max(1, Math.floor(Number(e.target.value) || 1)) })}
                  className="input-field !py-1.5 !text-sm text-center"
                  min="1"
                  step="1"
                />
              </div>
              <div>
                <label className="text-xs text-gray-500 mb-1 block">محصول تستی</label>
                <input
                  type="number"
                  value={config.trial_shop_products}
                  onChange={(e) => setConfig({ ...config, trial_shop_products: Number(e.target.value) })}
                  className="input-field !py-1.5 !text-sm text-center"
                />
              </div>
            </div>
            <button
              onClick={async () => {
                setConfigSaving(true);
                try {
                  await api.put('/users/plan-config/update/', config);
                  toast.success('تنظیمات ذخیره شد ✅');
                } catch { toast.error('خطا'); }
                finally { setConfigSaving(false); }
              }}
              disabled={configSaving}
              className="btn-primary text-sm py-2 px-4"
            >
              {configSaving ? 'در حال ذخیره...' : '💾 ذخیره تنظیمات'}
            </button>
          </div>
        )}

        <div className="space-y-2">
          {tree.map((root) => (
            <FeatureRow
              key={root.id}
              feature={root}
              expanded={expanded}
              toggle={toggle}
              editValues={editValues}
              saving={saving}
              updateValue={updateValue}
              saveFeature={saveFeature}
            />
          ))}
        </div>
      </div>
    </motion.div>
  );
}
