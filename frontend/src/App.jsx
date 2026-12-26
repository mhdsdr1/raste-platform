import { Routes, Route } from 'react-router-dom';
import { useEffect, lazy, Suspense } from 'react';
import useAuthStore from './store/authStore';
import NotificationSystem from './components/NotificationSystem';

const HomePage = lazy(() => import('./pages/Home/HomePage.jsx'));
const AuthPage = lazy(() => import('./pages/Auth/AuthPage.jsx'));
const ReferralTreePage = lazy(() => import('./pages/Admin/ReferralTreePage.jsx'));
const WalletPage = lazy(() => import('./pages/WalletPage.jsx'));
const PurchasePlanPage = lazy(() => import('./pages/PurchasePlanPage.jsx'));
const PanelFeaturesPage = lazy(() => import('./pages/Admin/PanelFeaturesPage.jsx'));
const MarketplacePage = lazy(() => import('./pages/Marketplace/MarketplacePage.jsx'));
const ProductPage = lazy(() => import('./pages/Product/ProductPage.jsx'));
const CheckoutPage = lazy(() => import('./pages/Checkout/CheckoutPage.jsx'));
const DashboardPage = lazy(() => import('./pages/Dashboard/DashboardPage.jsx'));
const OrdersPage = lazy(() => import('./pages/Orders/OrdersPage.jsx'));
const SellerShopsPage = lazy(() => import('./pages/Seller/ShopsPage.jsx'));
const SellerProductsPage = lazy(() => import('./pages/Seller/ProductsPage.jsx'));
const EditProductPage = lazy(() => import('./pages/Seller/EditProductPage.jsx'));
const EditShopPage = lazy(() => import('./pages/Seller/EditShopPage.jsx'));
const ShopPage = lazy(() => import('./pages/Shop/ShopPage.jsx'));
const RatingsPage = lazy(() => import('./pages/Ratings/RatingsPage.jsx'));
const ReportsPage = lazy(() => import('./pages/Ratings/ReportsPage.jsx'));
const AppealsPage = lazy(() => import('./pages/Admin/AppealsPage.jsx'));
const ControlCenterPage = lazy(() => import('./pages/Admin/ControlCenterPage.jsx'));
const MyReportsPage = lazy(() => import('./pages/MyReportsPage.jsx'));
const AppealPage = lazy(() => import('./pages/Seller/AppealPage.jsx'));
const SettingsPage = lazy(() => import('./pages/Admin/SettingsPage.jsx'));
const AnalyticsPage = lazy(() => import('./pages/Seller/AnalyticsPage.jsx'));
const ExpensesPage = lazy(() => import('./pages/Seller/ExpensesPage.jsx'));
const DebtsPage = lazy(() => import('./pages/Seller/DebtsPage.jsx'));
const InstallmentsPage = lazy(() => import('./pages/Seller/InstallmentsPage.jsx'));
const NotificationsPage = lazy(() => import('./pages/Notifications/NotificationsPage.jsx'));

function LoadingSpinner() {
  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="w-12 h-12 border-4 border-pink-200 border-t-pink-600 rounded-full animate-spin" />
    </div>
  );
}

export default function App() {
  const { fetchUser } = useAuthStore();

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (token) fetchUser();
  }, []);

  return (
    <Suspense fallback={<LoadingSpinner />}>
      <NotificationSystem />
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/auth" element={<AuthPage />} />
        <Route path="/marketplace" element={<MarketplacePage />} />
        <Route path="/product/:id" element={<ProductPage />} />
        <Route path="/checkout" element={<CheckoutPage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/orders" element={<OrdersPage />} />
        <Route path="/notifications" element={<NotificationsPage />} />
        <Route path="/seller/shops" element={<SellerShopsPage />} />
        <Route path="/seller/shops/:id/edit" element={<EditShopPage />} />
        <Route path="/seller/shops/:id/products" element={<SellerProductsPage />} />
        <Route path="/seller/products" element={<SellerProductsPage />} />
        <Route path="/seller/appeal/:id" element={<AppealPage />} />
        <Route path="/seller/products/:id/edit" element={<EditProductPage />} />
        <Route path="/shop/:slug" element={<ShopPage />} />
        <Route path="/ratings/:productId" element={<RatingsPage />} />
        <Route path="/admin/ratings/reports" element={<ReportsPage />} />
        <Route path="/admin/appeals" element={<AppealsPage />} />
        <Route path="/admin/control" element={<ControlCenterPage />} />
        <Route path="/admin/referral-tree" element={<ReferralTreePage />} />
        <Route path="/wallet" element={<WalletPage />} />
        <Route path="/purchase-plan" element={<PurchasePlanPage />} />
        <Route path="/admin/panel-features" element={<PanelFeaturesPage />} />
        <Route path="/my-reports" element={<MyReportsPage />} />
        <Route path="/admin/settings" element={<SettingsPage />} />
        <Route path="/seller/analytics" element={<AnalyticsPage />} />
        <Route path="/seller/expenses" element={<ExpensesPage />} />
        <Route path="/seller/debts" element={<DebtsPage />} />
        <Route path="/seller/installments" element={<InstallmentsPage />} />
      </Routes>
    </Suspense>
  );
}
