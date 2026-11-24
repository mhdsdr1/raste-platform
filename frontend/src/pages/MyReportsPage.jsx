import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import api from '../services/api';

export default function MyReportsPage() {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedReport, setSelectedReport] = useState(null);
  const [replyText, setReplyText] = useState('');
  const [replyAttachment, setReplyAttachment] = useState(null);
  const [sending, setSending] = useState(false);

  const fetchReports = async () => {
    setLoading(true);
    try {
      const res = await api.get('/shops/reports/my/');
      setReports(res.data.reports || []);
    } catch (e) {
      toast.error('خطا در بارگذاری');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchReports(); }, []);

  const openReport = (r) => {
    setSelectedReport(r);
    setReplyText('');
    setReplyAttachment(null);
  };

  const sendReply = async () => {
    if (!replyText.trim() && !replyAttachment) {
      toast.error('پاسخ یا عکس الزامی است');
      return;
    }
    setSending(true);
    try {
      const fd = new FormData();
      if (replyText) fd.append('reply', replyText);
      if (replyAttachment) fd.append('attachment', replyAttachment);
      const res = await api.post(`/shops/reports/${selectedReport.id}/reply/`, fd, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success(res.data.message);
      setSelectedReport(null);
      fetchReports();
    } catch (e) {
      toast.error(e?.response?.data?.error || 'خطا');
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#fdf2f8] pb-8">
      <header className="bg-white border-b sticky top-0 z-30">
        <div className="max-w-2xl mx-auto px-3 py-3 flex items-center gap-2">
          <Link to="/dashboard" className="text-xs text-gray-500 hover:text-pink-600">← داشبورد</Link>
          <h1 className="text-lg font-extrabold text-gray-800 flex-1">📨 گزارش‌های من</h1>
        </div>
      </header>

      <main className="max-w-2xl mx-auto px-3 py-4">
        {loading ? (
          <div className="text-center py-10 text-gray-400 text-xs">در حال بارگذاری...</div>
        ) : reports.length === 0 ? (
          <div className="text-center py-10 text-gray-400 text-xs bg-white rounded-2xl border">
            هنوز گزارشی ثبت نکرده‌اید
          </div>
        ) : (
          <div className="space-y-2">
            {reports.map(r => (
              <div
                key={r.id}
                onClick={() => openReport(r)}
                className={`bg-white rounded-xl border p-3 cursor-pointer hover:shadow-md transition-all ${
                  r.status === 'under_review' ? 'border-yellow-400 bg-yellow-50/30' :
                  r.status === 'confirmed' ? 'border-green-300' :
                  r.status === 'dismissed' ? 'border-gray-200' :
                  'border-blue-300'
                }`}
              >
                <div className="flex items-start justify-between mb-1">
                  <div className="flex-1">
                    <p className="text-xs font-bold text-gray-800">
                      {r.target_type_display}: {r.target_name || `#${r.target_id}`}
                    </p>
                    <p className="text-[10px] text-gray-500 truncate">{r.reason}</p>
                  </div>
                  <span className={`text-[9px] px-2 py-0.5 rounded font-bold ${
                    r.status === 'pending' ? 'bg-blue-100 text-blue-700' :
                    r.status === 'under_review' ? 'bg-yellow-100 text-yellow-700' :
                    r.status === 'confirmed' ? 'bg-green-100 text-green-700' :
                    'bg-gray-100 text-gray-600'
                  }`}>
                    {r.status_display}
                  </span>
                </div>
                {r.status === 'under_review' && r.info_request_message && (
                  <div className="mt-2 bg-yellow-50 border border-yellow-200 rounded p-2">
                    <p className="text-[10px] text-yellow-800 font-bold mb-0.5">📝 مدیر از شما خواسته:</p>
                    <p className="text-[11px] text-gray-700">{r.info_request_message}</p>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </main>

      {/* مودال جزئیات */}
      {selectedReport && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-3" onClick={() => setSelectedReport(null)}>
          <div className="bg-white rounded-2xl w-full max-w-md max-h-[90vh] flex flex-col" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between p-3 rounded-t-2xl bg-gradient-to-l from-pink-500 to-pink-600">
              <h3 className="font-bold text-white text-sm">جزئیات گزارش #{selectedReport.id}</h3>
              <button onClick={() => setSelectedReport(null)} className="text-white text-lg">✕</button>
            </div>

            <div className="p-3 space-y-3 overflow-y-auto flex-1">
              <div className="bg-gray-50 rounded-lg p-2">
                <p className="text-[10px] text-gray-500 mb-0.5">🎯 هدف</p>
                <p className="text-xs font-bold">{selectedReport.target_type_display}: {selectedReport.target_name || `#${selectedReport.target_id}`}</p>
              </div>

              <div>
                <p className="text-[10px] text-gray-500 mb-1">📝 متن گزارش شما</p>
                <div className="bg-white border rounded-lg p-2 text-xs text-gray-700">{selectedReport.reason}</div>
              </div>

              {selectedReport.screenshot_url && (
                <div>
                  <p className="text-[10px] text-gray-500 mb-1">📷 عکس پیوست شما</p>
                  <a href={selectedReport.screenshot_url} target="_blank" rel="noopener noreferrer">
                    <img src={selectedReport.screenshot_url} alt="اسکرین‌شات" className="w-full max-h-40 object-contain rounded-lg border bg-gray-50" />
                  </a>
                </div>
              )}

              {selectedReport.status === 'under_review' && (
                <>
                  <div className="bg-yellow-50 rounded-lg p-2 border border-yellow-200">
                    <p className="text-[10px] text-yellow-800 font-bold mb-1">📝 درخواست مدیر:</p>
                    <p className="text-xs text-gray-700">{selectedReport.info_request_message}</p>
                  </div>

                  {selectedReport.reporter_reply && (
                    <div className="bg-blue-50 rounded-lg p-2">
                      <p className="text-[10px] text-blue-700 font-bold mb-1">✅ پاسخ قبلی شما:</p>
                      <p className="text-xs text-gray-700">{selectedReport.reporter_reply}</p>
                    </div>
                  )}

                  <div>
                    <p className="text-[10px] text-gray-500 mb-1">💬 پاسخ شما</p>
                    <textarea
                      value={replyText}
                      onChange={e => setReplyText(e.target.value)}
                      rows={3}
                      className="w-full px-2 py-1.5 border rounded-lg text-xs resize-none"
                      placeholder="پاسخ خود را بنویسید..."
                    />
                  </div>

                  <div>
                    <p className="text-[10px] text-gray-500 mb-1">📎 عکس جدید (اختیاری)</p>
                    <input
                      type="file"
                      accept="image/*"
                      onChange={e => setReplyAttachment(e.target.files[0])}
                      className="w-full text-xs file:mr-2 file:py-1 file:px-3 file:rounded-lg file:border-0 file:text-[10px] file:font-bold file:bg-pink-50 file:text-pink-600"
                    />
                    {replyAttachment && <p className="text-[10px] text-green-600 mt-1">✅ {replyAttachment.name}</p>}
                  </div>
                </>
              )}

              {selectedReport.admin_note && selectedReport.status !== 'pending' && selectedReport.status !== 'under_review' && (
                <div className="bg-gray-50 rounded-lg p-2">
                  <p className="text-[10px] text-gray-500 mb-1">💬 پیام مدیر:</p>
                  <p className="text-xs text-gray-700">{selectedReport.admin_note}</p>
                </div>
              )}
            </div>

            <div className="p-3 border-t bg-gray-50 flex gap-2 rounded-b-2xl">
              {selectedReport.status === 'under_review' ? (
                <>
                  <button
                    onClick={sendReply}
                    disabled={sending}
                    className="flex-1 bg-pink-500 text-white py-2 rounded-lg text-xs font-bold disabled:opacity-50"
                  >
                    {sending ? 'در حال ارسال...' : '📤 ارسال پاسخ'}
                  </button>
                  <button onClick={() => setSelectedReport(null)} className="bg-gray-200 text-gray-600 px-4 py-2 rounded-lg text-xs font-bold">بستن</button>
                </>
              ) : (
                <button onClick={() => setSelectedReport(null)} className="flex-1 bg-gray-200 text-gray-700 py-2 rounded-lg text-xs font-bold">بستن</button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
