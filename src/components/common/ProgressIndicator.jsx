import React from 'react';
import { useApp } from '../../context/AppContext';
import { CheckCircle } from 'lucide-react';
import './ProgressIndicator.css';

const ProgressIndicator = ({ showPercentage = true, showSectionStatus = true }) => {
  const { state, isSectionComplete, getCompletionPercentage } = useApp();
  const completionPercentage = getCompletionPercentage();

  const sections = [
    { number: 1, name: 'Información General', id: 'section1' },
    { number: 2, name: 'Contexto Organizacional', id: 'section2' },
    { number: 3, name: 'Planificación Estratégica', id: 'section3' },
    { number: 4, name: 'Recursos y Capacidades', id: 'section4' },
    { number: 5, name: 'Procesos Operativos', id: 'section5' },
    { number: 6, name: 'Evaluación y Control', id: 'section6' },
    { number: 7, name: 'Innovación y Mejora', id: 'section7' },
    { number: 8, name: 'Resultados e Impacto', id: 'section8' }
  ];

  return (
    <div className="progress-indicator">
      {showPercentage && (
        <div className="progress-summary">
          <div className="progress-bar">
            <div 
              className="progress-fill" 
              style={{ width: `${completionPercentage}%` }}
            />
          </div>
          <span className="progress-percentage">
            {Math.round(completionPercentage)}% Completado
          </span>
        </div>
      )}
      
      {showSectionStatus && (
        <div className="sections-status">
          {sections.map((section) => {
            const isComplete = isSectionComplete(section.id);
            const isCurrent = state.currentSection === section.number;
            
            return (
              <div
                key={section.id}
                className={`section-status ${isComplete ? 'completed' : 'pending'} ${
                  isCurrent ? 'current' : ''
                }`}
              >
                <div className="section-indicator">
                  {isComplete ? (
                    <CheckCircle className="check-icon" size={16} />
                  ) : (
                    <span className="section-number">{section.number}</span>
                  )}
                </div>
                <span className="section-name">{section.name}</span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default ProgressIndicator;