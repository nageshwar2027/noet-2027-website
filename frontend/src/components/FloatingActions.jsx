import React, { useEffect, useState } from 'react';
import './FloatingActions.css';

const FloatingActions = () => {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const onScroll = () => {
      setVisible(window.scrollY > 220);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  const scrollTo = (id) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth' });
    }
  };

  return (
    <div className={`floating-actions-container${visible ? ' visible' : ''}`}>
      <button
        type="button"
        className="float-btn announcement-btn"
        onClick={() => scrollTo('announcements')}
        aria-label="Jump to Announcements"
      >
        <span className="float-btn-icon" aria-hidden="true">📢</span>
        <span className="float-btn-label">Announcements</span>
      </button>
      <button
        type="button"
        className="float-btn contact-btn"
        onClick={() => scrollTo('contact')}
        aria-label="Jump to Contact Us"
      >
        <span className="float-btn-icon" aria-hidden="true">✉️</span>
        <span className="float-btn-label">Contact Us</span>
      </button>
    </div>
  );
};

export default FloatingActions;
