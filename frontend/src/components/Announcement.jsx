import React from 'react';
import './Announcement.css';

const Announcement = () => {
  return (
    <section id="announcements" className="announcement-section" aria-labelledby="announcement-heading">
      <div className="container">
        <div className="announcement-card glass fade-in-up">
          <div className="announcement-header">
            <span className="announcement-badge">
              <span className="announcement-badge-dot" aria-hidden="true"></span>
              Official Notice
            </span>
            <h2 id="announcement-heading" className="announcement-title">
              Important Announcement: Extension of Submission Deadlines
            </h2>
          </div>

          <div className="announcement-body">
            <p>
              The Organizing Committee of the NOET-2027 National Conference is pleased to announce
              the extension of the submission deadlines.
            </p>

            <p className="announcement-schedule-intro">The revised schedule is as follows:</p>

            <ul className="announcement-schedule-list">
              <li>
                <span className="schedule-label">Abstract Submission Deadline</span>
                <strong className="schedule-date">10 January 2027</strong>
              </li>
              <li>
                <span className="schedule-label">Full-Length Manuscript Submission Deadline</span>
                <strong className="schedule-date">20 January 2027</strong>
              </li>
            </ul>

            <div className="announcement-conference-dates">
              <span>Conference Dates:</span>
              <strong>29–30 January 2027</strong>
            </div>

            <p>
              All prospective participants and authors are encouraged to take advantage of the
              extended deadlines and submit their abstracts and manuscripts within the revised
              schedule.
            </p>

            <p className="announcement-closing">
              We look forward to your participation in NOET-2027 at IIT (ISM) Dhanbad.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
};

export default Announcement;
