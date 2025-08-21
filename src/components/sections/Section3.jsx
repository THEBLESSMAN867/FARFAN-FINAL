import React from 'react';
import { useApp } from '../../context/AppContext';
import FormField from '../forms/FormField';
import './Section3.css';

const Section3 = () => {
  const { actions, getSectionData, getSectionValidationErrors } = useApp();
  const sectionData = getSectionData('section3');
  const validationErrors = getSectionValidationErrors('section3');

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    const fieldValue = type === 'checkbox' ? checked : value;
    
    actions.updateSectionData('section3', {
      [name]: fieldValue
    });

    if (validationErrors[name]) {
      const newErrors = { ...validationErrors };
      delete newErrors[name];
      actions.setValidationErrors('section3', newErrors);
    }
  };

  const planningHorizons = [
    { value: 'corto', label: 'Corto plazo (1 año)' },
    { value: 'mediano', label: 'Mediano plazo (2-3 años)' },
    { value: 'largo', label: 'Largo plazo (4+ años)' },
    { value: 'mixto', label: 'Combinación de horizontes' }
  ];

  const planningMaturityLevels = [
    { value: 'basico', label: 'Básico - Planificación informal' },
    { value: 'intermedio', label: 'Intermedio - Procesos estructurados' },
    { value: 'avanzado', label: 'Avanzado - Metodologías formales' },
    { value: 'experto', label: 'Experto - Planificación estratégica integral' }
  ];

  return (
    <div className="section3">
      <div className="section-header">
        <h3>Planificación Estratégica</h3>
        <p>
          Evaluemos cómo su organización desarrolla y ejecuta sus estrategias, 
          planes y objetivos a corto, mediano y largo plazo.
        </p>
      </div>

      <div className="form-grid">
        <div className="subsection">
          <h4>Proceso de Planificación</h4>
          
          <div className="form-row">
            <FormField
              label="¿Su organización cuenta con un plan estratégico formal?"
              name="hasStrategicPlan"
              type="radio"
              value={sectionData.hasStrategicPlan}
              onChange={handleInputChange}
              options={[
                { value: 'si', label: 'Sí, tenemos un plan estratégico vigente' },
                { value: 'en_desarrollo', label: 'Estamos desarrollando uno' },
                { value: 'no', label: 'No tenemos plan estratégico formal' }
              ]}
              required
              error={validationErrors.hasStrategicPlan}
            />
          </div>

          <div className="form-row">
            <FormField
              label="Horizonte de Planificación Principal"
              name="planningHorizon"
              type="select"
              value={sectionData.planningHorizon}
              onChange={handleInputChange}
              options={planningHorizons}
              required
              error={validationErrors.planningHorizon}
            />
          </div>

          <div className="form-row">
            <FormField
              label="Nivel de Madurez en Planificación"
              name="planningMaturity"
              type="select"
              value={sectionData.planningMaturity}
              onChange={handleInputChange}
              options={planningMaturityLevels}
              helperText="Seleccione el nivel que mejor describe su proceso de planificación"
            />
          </div>
        </div>

        <div className="subsection">
          <h4>Visión y Misión Organizacional</h4>
          
          <div className="form-row">
            <FormField
              label="Declaración de Misión"
              name="missionStatement"
              type="textarea"
              value={sectionData.missionStatement}
              onChange={handleInputChange}
              placeholder="Escriba la misión de su organización"
              rows={3}
              required
              error={validationErrors.missionStatement}
              helperText="¿Cuál es el propósito fundamental de su organización?"
            />
          </div>

          <div className="form-row">
            <FormField
              label="Declaración de Visión"
              name="visionStatement"
              type="textarea"
              value={sectionData.visionStatement}
              onChange={handleInputChange}
              placeholder="Escriba la visión de su organización"
              rows={3}
              required
              error={validationErrors.visionStatement}
              helperText="¿Hacia dónde se dirige su organización en el futuro?"
            />
          </div>

          <div className="form-row">
            <FormField
              name="missionVisionKnown"
              type="checkbox"
              checked={sectionData.missionVisionKnown}
              onChange={handleInputChange}
              label="La misión y visión son conocidas y comprendidas por todo el personal"
            />
          </div>
        </div>

        <div className="subsection">
          <h4>Objetivos Estratégicos</h4>
          
          <div className="form-row">
            <FormField
              label="Objetivos Estratégicos Principales (máximo 5)"
              name="strategicObjectives"
              type="textarea"
              value={sectionData.strategicObjectives}
              onChange={handleInputChange}
              placeholder="Liste los principales objetivos estratégicos de su organización"
              rows={5}
              helperText="Un objetivo por línea. Ejemplo: Incrementar la satisfacción del cliente al 90%"
            />
          </div>

          <div className="form-row two-columns">
            <FormField
              label="¿Los objetivos son medibles y específicos?"
              name="objectivesMeasurable"
              type="radio"
              value={sectionData.objectivesMeasurable}
              onChange={handleInputChange}
              options={[
                { value: 'si', label: 'Sí, todos son SMART' },
                { value: 'parcial', label: 'Algunos sí, otros no' },
                { value: 'no', label: 'No son específicos' }
              ]}
            />

            <FormField
              label="Frecuencia de Revisión de Objetivos"
              name="objectiveReviewFrequency"
              type="select"
              value={sectionData.objectiveReviewFrequency}
              onChange={handleInputChange}
              options={[
                { value: 'mensual', label: 'Mensual' },
                { value: 'trimestral', label: 'Trimestral' },
                { value: 'semestral', label: 'Semestral' },
                { value: 'anual', label: 'Anual' },
                { value: 'no_revisa', label: 'No se revisan regularmente' }
              ]}
            />
          </div>
        </div>

        <div className="subsection">
          <h4>Análisis del Entorno</h4>
          
          <div className="form-row">
            <FormField
              name="conductsSWOTAnalysis"
              type="checkbox"
              checked={sectionData.conductsSWOTAnalysis}
              onChange={handleInputChange}
              label="Realizamos análisis FODA (Fortalezas, Oportunidades, Debilidades, Amenazas) regularmente"
            />
          </div>

          <div className="form-row">
            <FormField
              name="monitorsCompetition"
              type="checkbox"
              checked={sectionData.monitorsCompetition}
              onChange={handleInputChange}
              label="Monitoreamos a la competencia y el entorno del sector"
            />
          </div>

          <div className="form-row">
            <FormField
              name="stakeholderAnalysis"
              type="checkbox"
              checked={sectionData.stakeholderAnalysis}
              onChange={handleInputChange}
              label="Identificamos y analizamos a los grupos de interés (stakeholders)"
            />
          </div>

          <div className="form-row">
            <FormField
              label="Principales Oportunidades Identificadas"
              name="keyOpportunities"
              type="textarea"
              value={sectionData.keyOpportunities}
              onChange={handleInputChange}
              placeholder="Describa las principales oportunidades del entorno"
              rows={3}
            />
          </div>

          <div className="form-row">
            <FormField
              label="Principales Amenazas o Riesgos"
              name="keyThreats"
              type="textarea"
              value={sectionData.keyThreats}
              onChange={handleInputChange}
              placeholder="Describa las principales amenazas o riesgos identificados"
              rows={3}
            />
          </div>
        </div>

        <div className="subsection">
          <h4>Implementación y Seguimiento</h4>
          
          <div className="form-row">
            <FormField
              label="¿Cómo se comunica la estrategia en la organización?"
              name="strategyCommunication"
              type="textarea"
              value={sectionData.strategyCommunication}
              onChange={handleInputChange}
              placeholder="Describa los métodos utilizados para comunicar la estrategia"
              rows={3}
            />
          </div>

          <div className="form-row">
            <FormField
              name="hasKPIs"
              type="checkbox"
              checked={sectionData.hasKPIs}
              onChange={handleInputChange}
              label="Utilizamos indicadores clave de rendimiento (KPIs) para medir el progreso"
            />
          </div>

          <div className="form-row">
            <FormField
              label="Principales Desafíos en la Implementación de la Estrategia"
              name="implementationChallenges"
              type="textarea"
              value={sectionData.implementationChallenges}
              onChange={handleInputChange}
              placeholder="¿Qué obstáculos encuentra para ejecutar su estrategia?"
              rows={3}
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export default Section3;