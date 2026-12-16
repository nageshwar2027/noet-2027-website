import React, { useRef, useState } from 'react';
import './Registration.css';
import { API_BASE_URL } from '../config.js';

const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10 MB
const ALLOWED_RECEIPT_EXTENSIONS = new Set(['pdf', 'jpg', 'jpeg', 'png']);

const getExtension = (filename = '') => {
  const idx = filename.lastIndexOf('.');
  return idx >= 0 ? filename.slice(idx + 1).toLowerCase() : '';
};

const formatApiErrors = (errorData) => {
  if (!errorData || typeof errorData !== 'object') {
    return 'Failed to register. Please verify all required fields and try again.';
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
    : 'Failed to register. Please verify all required fields and try again.';
};

const Registration = () => {
  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    phone: '',
    institution: '',
    payment_mode: '',
    participant_type: 'Others',
    transaction_id: '',
  });
  const [receiptFile, setReceiptFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [status, setStatus] = useState({ type: '', text: '' });
  const fileInputRef = useRef(null);

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0] || null;
    if (!selected) {
      setReceiptFile(null);
      return;
    }

    const ext = getExtension(selected.name);
    if (!ALLOWED_RECEIPT_EXTENSIONS.has(ext)) {
      setReceiptFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      setStatus({
        type: 'error',
        text: 'Payment receipt must be in PDF, JPG, or PNG format.',
      });
      return;
    }

    if (selected.size <= 0) {
      setReceiptFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      setStatus({
        type: 'error',
        text: 'The selected payment receipt file is empty.',
      });
      return;
    }

    if (selected.size > MAX_FILE_SIZE) {
      setReceiptFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      setStatus({
        type: 'error',
        text: 'Payment receipt file size must be 10 MB or smaller.',
      });
      return;
    }

    setStatus({ type: '', text: '' });
    setReceiptFile(selected);
  };

  const validateForm = () => {
    const trimmedName = formData.full_name.trim();
    if (trimmedName.length < 2) {
      return 'Please enter your full name.';
    }

    const trimmedEmail = formData.email.trim();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      return 'Please enter a valid email address.';
    }

    const trimmedPhone = formData.phone.trim();
    const digitsOnly = trimmedPhone.replace(/\D/g, '');
    if (!trimmedPhone || digitsOnly.length < 10 || digitsOnly.length > 15) {
      return 'Please enter a valid mandatory mobile/contact number (10 to 15 digits).';
    }

    if (formData.institution.trim().length < 2) {
      return 'Please enter your institution or organization.';
    }

    if (!receiptFile) {
      return 'Please upload your payment receipt / transaction slip (PDF, JPG, or PNG).';
    }

    const ext = getExtension(receiptFile.name);
    if (!ALLOWED_RECEIPT_EXTENSIONS.has(ext)) {
      return 'Payment receipt must be in PDF, JPG, or PNG format.';
    }

    if (receiptFile.size <= 0 || receiptFile.size > MAX_FILE_SIZE) {
      return 'Payment receipt must be a non-empty file of 10 MB or smaller.';
    }

    return '';
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const validationError = validateForm();
    if (validationError) {
      setStatus({ type: 'error', text: validationError });
      return;
    }

    const payload = new FormData();
    payload.append('full_name', formData.full_name.trim());
    payload.append('email', formData.email.trim());
    payload.append('phone', formData.phone.trim());
    payload.append('institution', formData.institution.trim());
    payload.append('participant_type', formData.participant_type);
    payload.append('payment_mode', formData.payment_mode.trim());
    payload.append('transaction_id', formData.transaction_id.trim());
    payload.append('payment_receipt', receiptFile);

    setSubmitting(true);
    setStatus({ type: 'info', text: 'Submitting registration and uploading payment receipt...' });
    try {
      const response = await fetch(`${API_BASE_URL}/api/register/`, {
        method: 'POST',
        body: payload,
      });

      const data = await response.json().catch(() => null);
      if (response.ok) {
        const regRef = data?.registration_id ? ` (Reference ID: ${data.registration_id})` : '';
        const emailNote =
          data?.email_status === 'sent'
            ? 'A confirmation email has been sent to your registered email address.'
            : 'Confirmation email delivery is queued for retry.';
        setStatus({
          type: 'success',
          text: `Registration submitted successfully${regRef}. Your payment receipt has been received and is pending verification. ${emailNote}`,
        });
        setFormData({
          full_name: '',
          email: '',
          phone: '',
          institution: '',
          payment_mode: '',
          participant_type: 'Others',
          transaction_id: '',
        });
        setReceiptFile(null);
        if (fileInputRef.current) fileInputRef.current.value = '';
      } else {
        setStatus({
          type: 'error',
          text: formatApiErrors(data),
        });
      }
    } catch {
      setStatus({ type: 'error', text: 'Error connecting to server. Please try again.' });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section id="registration" className="registration-section">
      <div className="container">
        <div className="section-heading fade-in-up">
          <span className="section-eyebrow">Delegate Participation</span>
          <h2>Registration</h2>
          <p className="section-subtitle">
            Online Registration Deadline: <strong>20 January 2027</strong> &nbsp;|&nbsp; Conference Dates:{' '}
            <strong>29–30 January 2027</strong>
          </p>
        </div>

        <div className="registration-grid">
          <div className="fees-info glass fade-in-up">
            <h3>Registration Fees</h3>
            <div className="fees-list">
              <div className="fee-item">
                <span className="fee-category">Industrial Personnel</span>
                <span className="fee-amount">₹12,000</span>
              </div>
              <div className="fee-item">
                <span className="fee-category">Faculty &amp; Scientists</span>
                <span className="fee-amount">₹8,000</span>
              </div>
              <div className="fee-item">
                <span className="fee-category">Students &amp; Scholars</span>
                <span className="fee-amount">₹3,000</span>
              </div>
              <div className="fee-item">
                <span className="fee-category">Others</span>
                <span className="fee-amount">₹8,000</span>
              </div>
            </div>

            <div className="bank-details">
              <h4>Payment Details</h4>
              <div className="payment-methods">
                <div className="qr-code-container">
                  <img src="/assets/qr_code.png" alt="Payment QR Code" />
                  <p>Scan to Pay</p>
                </div>
                <div className="bank-text-info">
                  <div className="bank-detail-row">
                    <strong>Account Name</strong>
                    <span>IIT ISM CEP ACCOUNT</span>
                  </div>
                  <div className="bank-detail-row">
                    <strong>Account Number</strong>
                    <span>110261358281</span>
                  </div>
                  <div className="bank-detail-row">
                    <strong>Bank</strong>
                    <span>CANARA BANK</span>
                  </div>
                  <div className="bank-detail-row">
                    <strong>IFSC Code</strong>
                    <span>CNRB0000986</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="registration-form glass fade-in-up delay-1">
            <h3>Register Now</h3>
            <p className="registration-form-note">
              Complete your fee payment using the bank details or QR code provided, then submit your
              registration details and upload your payment receipt below. Fields marked with * are required.
            </p>
            <form onSubmit={handleSubmit} className="form">
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="full_name">Full Name *</label>
                  <input
                    type="text"
                    id="full_name"
                    name="full_name"
                    required
                    value={formData.full_name}
                    onChange={handleChange}
                  />
                </div>
                <div className="form-group">
                  <label htmlFor="email">Email Address *</label>
                  <input
                    type="email"
                    id="email"
                    name="email"
                    required
                    value={formData.email}
                    onChange={handleChange}
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="phone">Mobile / Contact Number *</label>
                  <input
                    type="tel"
                    id="phone"
                    name="phone"
                    required
                    placeholder="+91 98765 43210"
                    value={formData.phone}
                    onChange={handleChange}
                  />
                </div>
                <div className="form-group">
                  <label htmlFor="participant_type">Participant Type *</label>
                  <select
                    id="participant_type"
                    name="participant_type"
                    value={formData.participant_type}
                    onChange={handleChange}
                    required
                  >
                    <option value="Industrial Personnel">Industrial Personnel</option>
                    <option value="Faculty/Scientist">Faculty / Scientist</option>
                    <option value="Student/Scholar">Student / Scholar</option>
                    <option value="Others">Others</option>
                  </select>
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="institution">Institution / Organization *</label>
                  <input
                    type="text"
                    id="institution"
                    name="institution"
                    required
                    value={formData.institution}
                    onChange={handleChange}
                  />
                </div>
                <div className="form-group">
                  <label htmlFor="payment_mode">Payment Mode</label>
                  <input
                    type="text"
                    id="payment_mode"
                    name="payment_mode"
                    placeholder="e.g., UPI, NEFT, Bank Transfer"
                    value={formData.payment_mode}
                    onChange={handleChange}
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="transaction_id">Transaction ID / UTR Number</label>
                  <input
                    type="text"
                    id="transaction_id"
                    name="transaction_id"
                    value={formData.transaction_id}
                    onChange={handleChange}
                  />
                </div>
                <div className="form-group">
                  <label htmlFor="payment_receipt">
                    Payment Receipt / Transaction Slip (PDF, JPG, PNG) *
                  </label>
                  <input
                    ref={fileInputRef}
                    type="file"
                    id="payment_receipt"
                    name="payment_receipt"
                    accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
                    required
                    onChange={handleFileChange}
                    className="receipt-file-input"
                  />
                  <span className="field-hint">
                    {receiptFile
                      ? `Selected: ${receiptFile.name} (${(receiptFile.size / 1024).toFixed(0)} KB)`
                      : 'Accepted formats: PDF, JPG, PNG (Max 10 MB)'}
                  </span>
                </div>
              </div>

              <button
                type="submit"
                className="btn btn-primary btn-submit"
                disabled={submitting}
              >
                {submitting ? 'Submitting...' : 'Submit Registration'}
              </button>
              {status.text && (
                <p className={`status-msg status-${status.type || 'info'}`}>{status.text}</p>
              )}
            </form>
          </div>
        </div>
      </div>
    </section>
  );
};

export default Registration;
