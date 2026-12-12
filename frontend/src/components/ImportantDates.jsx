import React from 'react';
import './ImportantDates.css';

const ImportantDates = () => {
  const dates = [
    { event: 'Commencement of Abstract Submission', date: '5 September 2026' },
    { event: 'Abstract Submission Deadline', date: '10 January 2027', extended: true },
    { event: 'Full-Length Manuscript Submission Deadline', date: '20 January 2027', extended: true },
    { event: 'Commencement of Registration', date: '8 December 2026' },
    { event: 'Online Registration Deadline', date: '20 January 2027' },
    { event: 'Conference Dates', date: '29–30 January 2027' },
  ];

  return (
    <section id="dates" className="dates-section">
      <div className="container">
        <div className="section-heading fade-in-up">
          <span className="section-eyebrow">Schedule &amp; Deadlines</span>
          <h2>Important Dates</h2>
          <p className="section-subtitle">
            Key milestones and revised submission deadlines for NOET-2027.
          </p>
        </div>

        <div className="timeline">
          {dates.map((item, index) => (
            <div
              key={item.event}
              className={`timeline-item glass fade-in-up delay-${(index % 3) + 1}${item.extended ? ' timeline-item-extended' : ''}`}
            >
              <div className="timeline-date">{item.date}</div>
              <div className="timeline-content">
                <h3>{item.event}</h3>
                {item.extended && <span className="timeline-badge">Extended</span>}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default ImportantDates;
