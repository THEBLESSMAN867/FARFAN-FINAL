import React, { useState } from 'react';
import { useApp } from '../../context/AppContext';
import { ChevronLeft, ChevronRight, Save, RotateCcw } from 'lucide-react';
import './SectionNavigator.css';

const SectionNavigator = ({ onSectionChange, showSaveButton = true, showResetButton = false }) => {
  const { 
    state, 
    actions, 
    canNavigateToSection,
    isSectionComplete,
    getSectionValidationErrors 
  } = useApp();
  
  const [showConfirmReset, setShowConfirmReset] = useState(false);

  const currentSection = state.currentSection;
  const validationErrors = getSectionValidationErrors(`section${currentSection}`);
  const hasValidationErrors = Object.keys(validationErrors).length > 0;

  const handlePrevious = () => {
    if (currentSection > 1) {
      const newSection = currentSection - 1;
      actions.setCurrentSection(newSection);
      onSectionChange?.(newSection);
    }
  };

  const handleNext = () => {
    if (currentSection < 8 && canNavigateToSection(currentSection + 1)) {
      const newSection = currentSection + 1;
      actions.setCurrentSection(newSection);
      onSectionChange?.(newSection);
    }
  };

  const handleSave = () => {
    // Mark current section as complete if no validation errors
    if (!hasValidationErrors) {
      actions.markSectionComplete(`section${currentSection}`);
      actions.setError('save', null); // Clear any previous save errors
      
      // Auto-advance to next section if available
      if (currentSection < 8) {
        setTimeout(() => {
          handleNext();
        }, 500);
      }
    } else {
      actions.setError('save', 'Por favor, complete todos los campos requeridos antes de guardar.');
    }
  };

  const handleReset = () => {
    if (showConfirmReset) {
      actions.resetSectionData(`section${currentSection}`);
      actions.clearValidationErrors(`section${currentSection}`);
      setShowConfirmReset(false);
    } else {
      setShowConfirmReset(true);
    }
  };

  const getSectionTitle = (sectionNumber) => {
    const titles = {
      1: 'Información General',
      2: 'Contexto Organizacional',
      3: 'Planificación Estratégica',
      4: 'Recursos y Capacidades',
      5: 'Procesos Operativos',
      6: 'Evaluación y Control',
      7: 'Innovación y Mejora',
      8: 'Resultados e Impacto'
    };
    return titles[sectionNumber] || `Sección ${sectionNumber}`;
  };

  return (
    <div className="section-navigator">
      <div className="section-info">
        <h2 className="section-title">
          Sección {currentSection}: {getSectionTitle(currentSection)}
        </h2>
        <div className="section-status">
          {isSectionComplete(`section${currentSection}`) && (
            <span className="status-badge completed">Completado</span>
          )}
          {hasValidationErrors && (
            <span className="status-badge errors">
              {Object.keys(validationErrors).length} error(es)
            </span>
          )}
        </div>
      </div>

      <div className="navigation-controls">
        <div className="nav-buttons">
          <button
            type="button"
            className="nav-button secondary"
            onClick={handlePrevious}
            disabled={currentSection === 1}
          >
            <ChevronLeft size={16} />
            Anterior
          </button>

          {showResetButton && (
            <button
              type="button"
              className={`nav-button danger ${showConfirmReset ? 'confirm' : ''}`}
              onClick={handleReset}
              onBlur={() => setShowConfirmReset(false)}
            >
              <RotateCcw size={16} />
              {showConfirmReset ? '¿Confirmar?' : 'Reiniciar'}
            </button>
          )}

          {showSaveButton && (
            <button
              type="button"
              className="nav-button primary"
              onClick={handleSave}
              disabled={hasValidationErrors}
            >
              <Save size={16} />
              Guardar
            </button>
          )}

          <button
            type="button"
            className="nav-button secondary"
            onClick={handleNext}
            disabled={currentSection === 8 || !canNavigateToSection(currentSection + 1)}
          >
            Siguiente
            <ChevronRight size={16} />
          </button>
        </div>

        <div className="section-counter">
          {currentSection} de 8
        </div>
      </div>

      {state.ui.errors.save && (
        <div className="error-message">
          {state.ui.errors.save}
        </div>
      )}
    </div>
  );
};

export default SectionNavigator;