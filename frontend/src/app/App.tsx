import { useLocation } from "react-router-dom";
import Header from "../components/layout/Header";
import Footer from "../components/layout/Footer";
import AppRoutes from "./AppRoutes";
import PageMetadata from './PageMetadata';
import '../features/catalog/styles/discovery.css';

export default function App() {
  const { pathname } = useLocation();
  const isHome = pathname === "/";
  return (
    <>
      <PageMetadata />
      {!isHome && <Header />}
      <AppRoutes />
      {!isHome && <Footer />}
    </>
  );
}
