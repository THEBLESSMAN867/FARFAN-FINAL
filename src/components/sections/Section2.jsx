import React from 'react';
import { useApp } from '../../context/AppContext';
import FormField from '../forms/FormField';
import './Section2.css';

const Section2 = () => {
  const { actions, getSectionData, getSectionValidationErrors } = useApp();
  const sectionData = getSectionData('section2');
  const validationErrors = getSectionValidationErrors('section2');

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    const fieldValue = type === 'checkbox' ? checked : value;
    
    actions.updateSectionData('section2', {
      [name]: fieldValue
    });

    if (validationErrors[name]) {
      const newErrors = { ...validationErrors };
      delete newErrors[name];
      actions.setValidationErrors('section2', newErrors);
    }
  };

  const organizationalCultures = [
    { value: 'jerarquica', label: 'Jerárquica (Clan)' },
    { value: 'mercado', label: 'Orientada al Mercado' },
    { value: 'adhocratica', label: 'Adhocrática (Innovadora)' },
    { value: 'burocratica', label: 'Burocrática (Proceso)' },
    { value: 'mixta', label: 'Cultura Mixta' }
  ];

  const leadershipStyles = [
    { value: 'autocratico', label: 'Autocrático' },
    { value: 'democratico', label: 'Democrático' },
    { value: 'laissez_faire', label: 'Laissez-faire' },
    { value: 'transformacional', label: 'Transformacional' },
    { value: 'transaccional', label: 'Transaccional' },
    { value: 'situacional', label: 'Situacional' }
  ];

  const communicationLevels = [
    { value: 'excelente', label: 'Excelente' },
    { value: 'buena', label: 'Buena' },
    { value: 'regular', label: 'Regular' },
    { value: 'deficiente', label: 'Deficiente' }
  ];

  return (
    <div className="section2">
      <div className="section-header">
        <h3>Contexto Organizacional</h3>
        <p>
          Analicemos la cultura, estructura y ambiente interno de su organización 
          para comprender mejor su contexto operativo.
        </p>
      </div>

      <div className="form-grid">
        <div className="subsection">
          <h4>Cultura Organizacional</h4>
          
          <div className="form-row">
            <FormField
              label="Tipo de Cultura Predominante"
              name="organizationalCulture"
              type="select"
              value={sectionData.organizationalCulture}
              onChange={handleInputChange}
              options={organizationalCultures}
              required
              error={validationErrors.organizationalCulture}
              helperText="Seleccione el tipo de cultura que mejor describe su organización"
            />
          </div>

          <div className="form-row">
            <FormField
              label="Valores Organizacionales"
              name="organizationalValues"
              type="textarea"
              value={sectionData.organizationalValues}
              onChange={handleInputChange}
              placeholder="Describa los valores fundamentales que guían a su organización"
              rows={3}
              helperText="Ejemplo: integridad, innovación, colaboración, excelencia"
            />
          </div>
        </div>

        <div className="subsection">
          <h4>Liderazgo y Gestión</h4>
          
          <div className="form-row two-columns">
            <FormField
              label="Estilo de Liderazgo Predominante"
              name="leadershipStyle"
              type="select"
              value={sectionData.leadershipStyle}
              onChange={handleInputChange}
              options={leadershipStyles}
              required
              error={validationErrors.leadershipStyle}
            />

            <FormField
              label="Niveles Jerárquicos"
              name="hierarchicalLevels"
              type="number"
              value={sectionData.hierarchicalLevels}
              onChange={handleInputChange}
              min="1"
              max="10"
              helperText="Número de niveles en la estructura organizacional"
            />
          </div>

          <div className="form-row">
            <FormField
              label="Describe el Proceso de Toma de Decisiones"
              name="decisionMaking"
              type="textarea"
              value={sectionData.decisionMaking}
              onChange={handleInputChange}
              placeholder="¿Cómo se toman las decisiones en su organización? ¿Quién participa?"
              rows={3}
            />
          </div>
        </div>

        <div className="subsection">
          <h4>Comunicación Interna</h4>
          
          <div className="form-row">
            <FormField
              label="Calidad de la Comunicación Interna"
              name="communicationLevel"
              type="radio"
              value={sectionData.communicationLevel}
              onChange={handleInputChange}
              options={communicationLevels}
              required
              error={validationErrors.communicationLevel}
            />
          </div>

          <div className="form-row">
            <FormField
              label="Canales de Comunicación Utilizados"
              name="communicationChannels"
              type="textarea"
              value={sectionData.communicationChannels}
              onChange={handleInputChange}
              placeholder="Describa los principales medios de comunicación interna (reuniones, email, intranet, etc.)"
              rows={3}
            />
          </div>
        </div>

        <div className="subsection">
          <h4>Ambiente Laboral</h4>
          
          <div className="form-row">
            <FormField
              name="workEnvironmentPositive"
              type="checkbox"
              checked={sectionData.workEnvironmentPositive}
              onChange={handleInputChange}
              label="El ambiente laboral es generalmente positivo y motivador"
            />
          </div>

          <div className="form-row">
            <FormField
              name="employeeSatisfaction"
              type="checkbox"
              checked={sectionData.employeeSatisfaction}
              onChange={handleInputChange}
              label="Los empleados se sienten satisfechos con su trabajo"
            />
          </div>

          <div className="form-row">
            <FormField
              name="teamCollaboration"
              type="checkbox"
              checked={sectionData.teamCollaboration}
              onChange={handleInputChange}
              label="Existe una buena colaboración entre equipos y departamentos"
            />
          </div>

          <div className="form-row">
            <FormField
              label="Principales Desafíos del Ambiente Laboral"
              name="workplaceChallenges"
              type="textarea"
              value={sectionData.workplaceChallenges}
              onChange={handleInputChange}
              placeholder="Describa los principales retos o problemas en el ambiente de trabajo"
              rows={3}
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export default Section2;