import { Link } from "react-router-dom";
import { useSiteContent } from '../../features/content/api';
import { ContentBlocks } from '../../features/content/ContentBlocks';

export default function Footer() {
  const site = useSiteContent();
  const footer = site.data?.data.find(row => row.slug === 'footer');
  const brand = site.data?.data.find(row => row.slug === 'brand');
  return (
      <footer id="contact" className="ht-footer">
        <div className="ht-footer-topline" aria-hidden="true" />
        <div className="ht-container ht-footer-grid">
          <div>
            <Link to="/" className="ht-footer-brand">{brand?.title || 'Healing Tourism'}</Link>
            <p className="ht-footer-copy">
              {footer?.summary || 'Khám phá những miền xanh và hành trình của bạn.'}
            </p>
            {footer && <ContentBlocks blocks={footer.blocks} />}
          </div>
          <div>
            <h3 className="ht-footer-heading">Khám phá</h3>
            <ul className="ht-footer-links">
              <li><Link to="/tours">Khám phá tour</Link></li>
              <li><Link to="/destinations">Điểm đến</Link></li>
              {['blog', 'about', 'faq', 'policies', 'contact', 'newsletter'].map((p, i) => <li key={p}><Link to={`/${p}`}>{['Cẩm nang', 'Giới thiệu', 'Câu hỏi thường gặp', 'Chính sách', 'Liên hệ', 'Bản tin'][i]}</Link></li>)}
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
              <li><Link to="/support">Hỗ trợ khách hàng</Link></li>
              <li><Link to="/inbox">Thông báo</Link></li>
              <li><Link to="/management">Quản trị hệ thống</Link></li>
            </ul>
          </div>
        </div>
        <div className="ht-container ht-footer-bottom">
          <span>{footer?.title || brand?.title || 'Healing Tourism'}</span>
        </div>
      </footer>
  );
}
