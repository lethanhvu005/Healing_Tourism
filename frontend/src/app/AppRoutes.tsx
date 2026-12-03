import { Route, Routes } from "react-router-dom";
import Home from "../features/home/pages/HomePage";
import Tours from "../features/catalog/pages/ToursPage";
import TourDetails from "../features/catalog/pages/TourDetailsPage";
import Destinations from "../features/catalog/pages/DestinationsPage";
import DestinationDetails from "../features/catalog/pages/DestinationDetailsPage";
import LoginPage from "../features/auth/pages/LoginPage";
import RegisterPage from "../features/auth/pages/RegisterPage";
import FavoritesPage from "../features/account/pages/FavoritesPage";
import ProfilePage from "../features/account/pages/ProfilePage";
import CheckoutPage from "../features/booking/pages/CheckoutPage";
import MyBookingsPage from "../features/booking/pages/MyBookingsPage";
import BookingDetailPage from "../features/booking/pages/BookingDetailPage";
import PaymentPage from "../features/booking/pages/PaymentPage";
import RecoveryPage from '../features/auth/pages/RecoveryPage';
import OperationsPage from '../features/operations/OperationsPage';
import PartnerPortalPage from '../features/partner/PartnerPortalPage';
import { BlogPage, ContentPage, NewsletterPage } from '../features/content/ContentPages';
import { SupportPage } from '../features/content/CustomerContent';
import { ActivitiesPage, ActivityPage, ExplorePage, NotFoundPage } from '../features/catalog/pages/DiscoveryPages';

export default function AppRoutes() {
  return (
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
        <Route path="/search" element={<Tours searchPage />} />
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
  );
}
