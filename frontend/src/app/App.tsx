import { useLocation } from "react-router-dom";
import Header from "../components/layout/Header";
import Footer from "../components/layout/Footer";
import AppRoutes from "./AppRoutes";

export default function App() {
  const { pathname } = useLocation();
  const isHome = pathname === "/";
  return (
    <>
      {!isHome && <Header />}
      <AppRoutes />
      {!isHome && <Footer />}
    </>
  );
}
