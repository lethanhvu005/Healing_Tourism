import { Link } from "react-router-dom";

export default function Footer() {
  return (
      <footer id="contact" className="ht-footer">
        <div className="ht-footer-topline" aria-hidden="true" />
        <div className="ht-container ht-footer-grid">
          <div>
            <Link to="/" className="ht-footer-brand">Healing Tourism</Link>
            <p className="ht-footer-copy">
              Khám phá những điểm đến bình yên tại Việt Nam, đặt tour xác minh an toàn trực tiếp từ PostgreSQL qua Django REST API.
            </p>
          </div>
          <div>
            <h3 className="ht-footer-heading">Khám phá</h3>
            <ul className="ht-footer-links">
              <li><Link to="/tours">Khám phá tour</Link></li>
              <li><Link to="/destinations">Điểm đến</Link></li>
              <li><Link to="/favorites">Yêu thích</Link></li>
              <li><Link to="/my-bookings">Đơn của tôi</Link></li>
            </ul>
          </div>
          <div>
            <h3 className="ht-footer-heading">Tài khoản &amp; Vận hành</h3>
            <ul className="ht-footer-links">
              <li><Link to="/login">Đăng nhập</Link></li>
              <li><Link to="/register">Đăng ký</Link></li>
              <li><Link to="/profile">Hồ sơ cá nhân</Link></li>
              <li><a href="/admin/">Quản trị hệ thống</a></li>
            </ul>
          </div>
        </div>
        <div className="ht-container ht-footer-bottom">
          <span>Healing Tourism · Dữ liệu tour được cung cấp bởi Django REST API và PostgreSQL.</span>
        </div>
      </footer>
  );
}
