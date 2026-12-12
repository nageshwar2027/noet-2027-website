import React from 'react';
import Header from './components/Header';
import Hero from './components/Hero';
import InfoBar from './components/InfoBar';
import Announcement from './components/Announcement';
import About from './components/About';
import Themes from './components/Themes';
import ImportantDates from './components/ImportantDates';
import Committees from './components/Committees';
import Registration from './components/Registration';
import Footer from './components/Footer';
import FloatingActions from './components/FloatingActions';

function App() {
  return (
    <div className="app">
      <Header />
      <Hero />
      <InfoBar />
      <Announcement />
      <About />
      <Themes />
      <ImportantDates />
      <Committees />
      <Registration />
      <Footer />
      <FloatingActions />
    </div>
  );
}

export default App;
