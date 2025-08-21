import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import LoadingSpinner from './common/LoadingSpinner';
import ProgressIndicator from './common/ProgressIndicator';
import SectionNavigator from './navigation/SectionNavigator';
import Dashboard from './Dashboard';

// Import all sections
import Section1 from './sections/Section1';
import Section2 from './sections/Section2';
import Section3 from './sections/Section3';
// Note: Sections 4-8 would be imported here when implemented

import './MainApplication.css';

const MainApplication = () => {
  const { state, actions } = useApp();
  const [showDashboard, setShowDashboard] = useState(false);

  // Handle auto-save functionality
  useEffect(() => {
    if (state.preferences.autoSave) {
      const interval = setInterval(() => {
        // Auto-save logic could be implemented here
        console.log('Auto-saving data...');
      }, 30000); // Auto-save every 30 seconds

      return () => clearInterval(interval);
    }
  }, [state.preferences.autoSave]);

  // Load mock dashboard data on component mount
  useEffect(() => {
    // You could replace this with real data loading logic
    import('../data/mockData').then(({ mockData }) => {
      actions.setDashboardData(mockData);
    });
  }, [actions]);

  const renderCurrentSection = () => {
    switch (state.currentSection) {
      case 1:
        return <Section1 />;
      case 2:
        return <Section2 />;
      case 3:
        return <Section3 />;
      case 4:
        return <div className="placeholder-section">Sección 4 - En desarrollo</div>;
      case 5:
        return <div className="placeholder-section">Sección 5 - En desarrollo</div>;
      case 6:
        return <div className="placeholder-section">Sección 6 - En desarrollo</div>;
      case 7:
        return <div className="placeholder-section">Sección 7 - En desarrollo</div>;
      case 8:
        return <div className="placeholder-section">Sección 8 - En desarrollo</div>;
      default:
        return <Section1 />;
    }
  };

  const handleSectionChange = (newSection) => {
    // Smooth scroll to top when changing sections
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const toggleDashboard = () => {
    setShowDashboard(!showDashboard);
  };

  if (state.ui.isLoading) {
    return <LoadingSpinner size="large" overlay message="Cargando aplicación..." />;
  }

  return (
    <div className={`main-application theme-${state.ui.theme}`}>
      <header className="app-header">
        <div className="header-content">
          <div className="header-left">
            <h1>Sistema de Evaluación Organizacional</h1>
            <span className="version">v1.0</span>
          </div>
          <div className="header-actions">
            <button 
              className={`dashboard-toggle ${showDashboard ? 'active' : ''}`}
              onClick={toggleDashboard}
            >
              {showDashboard ? 'Volver al Formulario' : 'Ver Dashboard'}
            </button>
          </div>
        </div>
      </header>

      <main className="app-main">
        {showDashboard ? (
          <div className="dashboard-container">
            <Dashboard data={state.dashboardData?.dimensions || []} />
          </div>
        ) : (
          <>
            <div className="form-container">
              <div className="form-sidebar">
                <ProgressIndicator />
              </div>
              
              <div className="form-content">
                <SectionNavigator 
                  onSectionChange={handleSectionChange}
                  showResetButton={true}
                />
                
                <div className="section-content">
                  {renderCurrentSection()}
                </div>
              </div>
            </div>
          </>
        )}
      </main>

      <footer className="app-footer">
        <div className="footer-content">
          <div className="footer-left">
            <p>&copy; 2024 Sistema de Evaluación Organizacional</p>
          </div>
          <div className="footer-right">
            <span>
              Progreso: {Math.round(state.ui.completedSections.size / 8 * 100)}%
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default MainApplication;