import React from 'react';
import './Awards.css';

const awardsList = [
  {
    rank: '1st',
    tier: 'gold',
    title: 'First Prize',
    subtitle: 'Best Research Presentation',
    description:
      'Awarded for outstanding originality, scientific depth, and presentation quality at NOET-2027.',
    note: 'Prize details to be announced',
  },
  {
    rank: '2nd',
    tier: 'silver',
    title: 'Second Prize',
    subtitle: 'Runner-Up Presentation',
    description:
      'Recognizing exemplary research contribution and technical excellence in net-zero emission technologies.',
    note: 'Prize details to be announced',
  },
  {
    rank: '3rd',
    tier: 'bronze',
    title: 'Third Prize',
    subtitle: 'Meritorious Presentation',
    description:
      'Honouring impactful innovation and promising methodology towards sustainable industrial development.',
    note: 'Prize details to be announced',
  },
];

const Awards = () => {
  return (
    <section id="awards" className="awards-section" aria-labelledby="awards-heading">
      <div className="container">
        <div className="section-heading fade-in-up">
          <span className="section-eyebrow">Recognition &amp; Excellence</span>
          <h2 id="awards-heading">Awards and Prizes</h2>
          <p className="section-subtitle">
            Celebrating excellence in research and technical presentations across all conference themes.
          </p>
        </div>

        <div className="awards-grid">
          {awardsList.map((award, index) => (
            <article
              key={award.title}
              className={`award-card award-card-${award.tier} glass fade-in-up delay-${(index % 3) + 1}`}
            >
              <div className="award-card-top">
                <span className="award-rank-badge">{award.rank}</span>
                <span className="award-tier-tag">{award.subtitle}</span>
              </div>
              <h3>{award.title}</h3>
              <p className="award-description">{award.description}</p>
              <div className="award-footer">
                <span className="award-status-pill">{award.note}</span>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Awards;
