import React, { useState } from 'react';
import './AbstractModal.css';
import { API_BASE_URL } from '../config.js';

const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10 MB
const ALLOWED_ABSTRACT_EXTENSIONS = new Set(['pdf', 'doc', 'docx']);

const THEME_OPTIONS = [
  'Clean Energy Innovation',
  'Carbon Capture, Utilization & Storage (CCUS)',
  'Green Hydrogen',
  'Renewable Energy',
  'Energy Storage Systems',
  'Materials Science & Nanotechnology',
  'Electro, Chemical, Bio & Photo-catalysis',
  'Circular Economy',
  'Other Relevant Areas',
];

const formatModalError = (errorData) => {
  if (!errorData || typeof errorData !== 'object') {
    return 'Submission failed. Please check all fields and try again.';
  }
  if (typeof errorData.error === 'string') return errorData.error;
  if (typeof errorData.detail === 'string') return errorData.detail;

  const messages = [];
  for (const [field, val] of Object.entries(errorData)) {
    const label = field.replace(/_/g, ' ');
    if (Array.isArray(val) && val.length > 0) {
      messages.push(`${label}: ${val[0]}`);
    } else if (typeof val === 'string') {
      messages.push(`${label}: ${val}`);
    }
  }
  return messages.length > 0
    ? messages.join(' ')
    : 'Submission failed. Please check all fields and try again.';
};

const AbstractModal = ({ isOpen, onClose }) => {
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    phone: '',
    institution: '',
    abstract_title: '',
    theme: THEME_OPTIONS[0],
  });
  const [file, setFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [status, setStatus] = useState('');

  if (!isOpen) return null;

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0] || null;
    if (!selected) {
      setFile(null);
      return;
    }
    const idx = selected.name.lastIndexOf('.');
    const ext = idx >= 0 ? selected.name.slice(idx + 1).toLowerCase() : '';
    if (!ALLOWED_ABSTRACT_EXTENSIONS.has(ext)) {
      setFile(null);
      setStatus('Please upload an abstract in PDF, DOC, or DOCX format.');
      return;
    }
    if (selected.size <= 0 || selected.size > MAX_FILE_SIZE) {
      setFile(null);
      setStatus('Abstract file must be non-empty and 10 MB or smaller.');
      return;
    }
    setStatus('');
    setFile(selected);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const digitsOnly = formData.phone.trim().replace(/\D/g, '');
    if (!formData.phone.trim() || digitsOnly.length < 10 || digitsOnly.length > 15) {
      setStatus('Please enter a valid mandatory mobile/contact number (10 to 15 digits).');
      return;
    }
    if (formData.abstract_title.trim().length < 5) {
      setStatus('Please enter a descriptive abstract title (at least 5 characters).');
      return;
    }
    if (!file) {
      setStatus('Please upload an abstract document.');
      return;
    }

    const submitData = new FormData();
    submitData.append('name', formData.name.trim());
    submitData.append('email', formData.email.trim());
    submitData.append('phone', formData.phone.trim());
    submitData.append('institution', formData.institution.trim());
    submitData.append('abstract_title', formData.abstract_title.trim());
    submitData.append('theme', formData.theme);
    submitData.append('document', file);

    setSubmitting(true);
    setStatus('Submitting...');
    try {
      const response = await fetch(`${API_BASE_URL}/api/submit-abstract/`, {
        method: 'POST',
        body: submitData,
      });

      const data = await response.json().catch(() => null);
      if (response.ok) {
        const absRef = data?.abstract_id ? ` (${data.abstract_id})` : '';
        const emailNote =
          data?.email_status === 'sent'
            ? 'Confirmation and registration instructions have been sent to your email.'
            : 'Your abstract is saved; confirmation emails are queued for retry.';
        setStatus(`Abstract submitted successfully${absRef}! ${emailNote}`);
        setFormData({
          name: '',
          email: '',
          phone: '',
          institution: '',
          abstract_title: '',
          theme: THEME_OPTIONS[0],
        });
        setFile(null);
        setTimeout(() => {
          onClose();
          setStatus('');
        }, 3000);
      } else {
        setStatus(formatModalError(data));
      }
    } catch {
      setStatus('Error connecting to the server.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <button className="close-btn" onClick={onClose} aria-label="Close modal">&times;</button>

        <div className="modal-header">
          <h2>Submit Your Abstract</h2>
          <p className="modal-subtitle">
            Abstract Submission Deadline: <strong>10 January 2027</strong>. Please use the official
            abstract template before submitting.
          </p>
        </div>

        <div className="template-buttons">
          <a href="/extras/N0ET27_Abstract_Template (1).docx" download className="btn-template">
            📄 Abstract Template
          </a>
        </div>

        <form onSubmit={handleSubmit} className="abstract-form">
          <div className="form-group">
            <label htmlFor="abs_name">Corresponding Author Name *</label>
            <input type="text" id="abs_name" name="name" required value={formData.name} onChange={handleChange} />
          </div>

          <div className="form-group">
            <label htmlFor="abs_email">Email Address *</label>
            <input type="email" id="abs_email" name="email" required value={formData.email} onChange={handleChange} />
          </div>

          <div className="form-group">
            <label htmlFor="abs_phone">Mobile / Contact Number *</label>
            <input
              type="tel"
              id="abs_phone"
              name="phone"
              required
              placeholder="+91 98765 43210"
              value={formData.phone}
              onChange={handleChange}
            />
          </div>

          <div className="form-group">
            <label htmlFor="abstract_title">Abstract Title *</label>
            <input
              type="text"
              id="abstract_title"
              name="abstract_title"
              required
              minLength={5}
              placeholder="Enter the title of your abstract"
              value={formData.abstract_title}
              onChange={handleChange}
            />
          </div>

          <div className="form-group">
            <label htmlFor="abs_theme">Thematic Area / Track *</label>
            <select id="abs_theme" name="theme" required value={formData.theme} onChange={handleChange}>
              {THEME_OPTIONS.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="abs_institution">Institution / Organization</label>
            <input type="text" id="abs_institution" name="institution" value={formData.institution} onChange={handleChange} />
          </div>

          <div className="form-group file-upload-group">
            <label htmlFor="document">Upload Abstract (PDF/DOCX) *</label>
            <div className="file-input-wrapper">
              <input
                type="file"
                id="document"
                name="document"
                accept=".pdf,.doc,.docx"
                required
                onChange={handleFileChange}
              />
              <div className="file-input-label">
                {file ? (
                  <>
                    <span className="file-icon">✓</span>
                    <span className="file-name">{file.name}</span>
                  </>
                ) : (
                  <>
                    <span className="file-icon">↑</span>
                    <span>Click to upload or drag and drop</span>
                    <span className="file-hint">PDF, DOC, DOCX (Max 10MB)</span>
                  </>
                )}
              </div>
            </div>
          </div>

          <button type="submit" className="btn btn-primary btn-submit" disabled={submitting}>
            {submitting ? 'Submitting...' : 'Submit Abstract'}
          </button>
          {status && <p className="status-msg">{status}</p>}
        </form>
      </div>
    </div>
  );
};

export default AbstractModal;
