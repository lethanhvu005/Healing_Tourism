import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import Home from "../features/home/pages/HomePage";
const Tours = lazy(() => import("../features/catalog/pages/ToursPage"));
const TourDetails = lazy(() => import("../features/catalog/pages/TourDetailsPage"));
const Destinations = lazy(() => import("../features/catalog/pages/DestinationsPage"));
const DestinationDetails = lazy(() => import("../features/catalog/pages/DestinationDetailsPage"));
const LoginPage = lazy(() => import("../features/auth/pages/LoginPage"));
const RegisterPage = lazy(() => import("../features/auth/pages/RegisterPage"));
const FavoritesPage = lazy(() => import("../features/account/pages/FavoritesPage"));
const ProfilePage = lazy(() => import("../features/account/pages/ProfilePage"));
const CheckoutPage = lazy(() => import("../features/booking/pages/CheckoutPage"));
const MyBookingsPage = lazy(() => import("../features/booking/pages/MyBookingsPage"));
const BookingDetailPage = lazy(() => import("../features/booking/pages/BookingDetailPage"));
const PaymentPage = lazy(() => import("../features/booking/pages/PaymentPage"));
const RecoveryPage = lazy(() => import('../features/auth/pages/RecoveryPage'));
const OperationsPage = lazy(() => import('../features/operations/OperationsPage'));
const PartnerPortalPage = lazy(() => import('../features/partner/PartnerPortalPage'));
const BlogPage = lazy(() => import("../features/content/ContentPages").then(module => ({ default: module.BlogPage })));
const ContentPage = lazy(() => import("../features/content/ContentPages").then(module => ({ default: module.ContentPage })));
const NewsletterPage = lazy(() => import("../features/content/ContentPages").then(module => ({ default: module.NewsletterPage })));
const SupportPage = lazy(() => import("../features/content/CustomerContent").then(module => ({ default: module.SupportPage })));
const ActivitiesPage = lazy(() => import("../features/catalog/pages/DiscoveryPages").then(module => ({ default: module.ActivitiesPage })));
const ActivityPage = lazy(() => import("../features/catalog/pages/DiscoveryPages").then(module => ({ default: module.ActivityPage })));
const ExplorePage = lazy(() => import("../features/catalog/pages/DiscoveryPages").then(module => ({ default: module.ExplorePage })));
const NotFoundPage = lazy(() => import("../features/catalog/pages/DiscoveryPages").then(module => ({ default: module.NotFoundPage })));
const SearchResultsPage = lazy(() => import("../features/search/pages/SearchResultsPage"));
const ExperiencesPage = lazy(() => import("../features/community/pages/ExperiencesPage"));
const MyPostsPage = lazy(() => import("../features/community/pages/MyPostsPage"));
const SavedPostsPage = lazy(() => import("../features/community/pages/SavedPostsPage"));
const GuidesListPage = lazy(() => import("../features/guides/pages/GuidesListPage"));
const OwnGuideProfilePage = lazy(() => import("../features/guides/pages/OwnGuideProfilePage"));
const GuideProfilePage = lazy(() => import("../features/guides/pages/GuideProfilePage"));

export default function AppRoutes() {
  return (
      <Suspense fallback={<main className="content page"><p role="status">Đang tải trang…</p></main>}>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/blog" element={<BlogPage />} />
        <Route path="/blog/:slug" element={<ContentPage />} />
        {['about', 'contact', 'faq', 'policies'].map(page => <Route key={page} path={`/${page}`} element={<ContentPage page={page} />} />)}
        <Route path="/newsletter" element={<NewsletterPage />} />
        <Route path="/support" element={<SupportPage key="support" />} />
        <Route path="/support/:id" element={<SupportPage key="ticket" />} />
        <Route path="/inbox" element={<SupportPage key="inbox" inbox />} />
        <Route path="/management" element={<OperationsPage />} />
        <Route path="/management/:section" element={<OperationsPage />} />
        <Route path="/management/:section/:id" element={<OperationsPage />} />
        <Route path="/partner" element={<PartnerPortalPage />} />
        <Route path="/partner/:section" element={<PartnerPortalPage />} />
        <Route path="/tours" element={<Tours />} />
        <Route path="/search" element={<SearchResultsPage />} />
        <Route path="/experiences" element={<ExperiencesPage />} />
        <Route path="/my-posts" element={<MyPostsPage />} />
        <Route path="/saved-posts" element={<SavedPostsPage />} />
        <Route path="/guides" element={<GuidesListPage />} />
        <Route path="/guides/me" element={<OwnGuideProfilePage />} />
        <Route path="/guides/:slug" element={<GuideProfilePage />} />
        <Route path="/explore" element={<ExplorePage />} />
        <Route path="/activities" element={<ActivitiesPage />} />
        <Route path="/activities/:slug" element={<ActivityPage />} />
        <Route path="/tours/:slug" element={<TourDetails />} />
        <Route path="/destinations" element={<Destinations />} />
        <Route path="/destinations/:slug" element={<DestinationDetails />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<RecoveryPage key="forgot" mode="forgot" />} />
        <Route path="/reset-password" element={<RecoveryPage key="reset" mode="reset" />} />
        <Route path="/verify-email" element={<RecoveryPage key="verify" mode="verify" />} />
        <Route path="/favorites" element={<FavoritesPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/checkout" element={<CheckoutPage />} />
        <Route path="/payment/:bookingId" element={<PaymentPage />} />
        <Route path="/bookings/:bookingId/confirmation" element={<BookingDetailPage />} />
        <Route path="/bookings/:bookingId" element={<BookingDetailPage />} />
        <Route path="/my-bookings" element={<MyBookingsPage />} />
        <Route path="/my-bookings/:bookingId" element={<BookingDetailPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
      </Suspense>
  );
}
