import React from 'react';
import { useApp } from '../../context/AppContext';
import FormField from '../forms/FormField';
import './Section1.css';

const Section1 = () => {
  const { actions, getSectionData, getSectionValidationErrors } = useApp();
  const sectionData = getSectionData('section1');
  const validationErrors = getSectionValidationErrors('section1');

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    const fieldValue = type === 'checkbox' ? checked : value;
    
    actions.updateSectionData('section1', {
      [name]: fieldValue
    });

    // Clear validation error for this field
    if (validationErrors[name]) {
      const newErrors = { ...validationErrors };
      delete newErrors[name];
      actions.setValidationErrors('section1', newErrors);
    }
  };

  const validateField = (name, value) => {
    const errors = { ...validationErrors };

    switch (name) {
      case 'organizationName':
        if (!value || value.trim().length < 2) {
          errors[name] = 'El nombre de la organización debe tener al menos 2 caracteres';
        } else {
          delete errors[name];
        }
        break;
      case 'organizationType':
        if (!value) {
          errors[name] = 'Debe seleccionar un tipo de organización';
        } else {
          delete errors[name];
        }
        break;
      case 'sector':
        if (!value) {
          errors[name] = 'Debe seleccionar un sector';
        } else {
          delete errors[name];
        }
        break;
      case 'employeeCount':
        if (!value || isNaN(value) || parseInt(value) < 1) {
          errors[name] = 'Debe ingresar un número válido de empleados';
        } else {
          delete errors[name];
        }
        break;
      case 'contactEmail':
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!value || !emailRegex.test(value)) {
          errors[name] = 'Debe ingresar un email válido';
        } else {
          delete errors[name];
        }
        break;
      default:
        break;
    }

    actions.setValidationErrors('section1', errors);
  };

  const handleBlur = (e) => {
    const { name, value } = e.target;
    validateField(name, value);
  };

  // Organization types options
  const organizationTypes = [
    { value: 'publica', label: 'Organización Pública' },
    { value: 'privada', label: 'Empresa Privada' },
    { value: 'mixta', label: 'Empresa Mixta' },
    { value: 'ong', label: 'ONG / Fundación' },
    { value: 'cooperativa', label: 'Cooperativa' },
    { value: 'otro', label: 'Otro' }
  ];

  // Sector options
  const sectors = [
    { value: 'agricultura', label: 'Agricultura y Ganadería' },
    { value: 'educacion', label: 'Educación' },
    { value: 'salud', label: 'Salud y Bienestar' },
    { value: 'tecnologia', label: 'Tecnología e Innovación' },
    { value: 'comercio', label: 'Comercio y Servicios' },
    { value: 'manufactura', label: 'Manufactura e Industria' },
    { value: 'transporte', label: 'Transporte y Logística' },
    { value: 'construccion', label: 'Construcción e Infraestructura' },
    { value: 'energia', label: 'Energía y Recursos Naturales' },
    { value: 'turismo', label: 'Turismo y Hospitalidad' },
    { value: 'gobierno', label: 'Administración Pública' },
    { value: 'otro', label: 'Otro' }
  ];

  return (
    <div className="section1">
      <div className="section-header">
        <h3>Información General de la Organización</h3>
        <p>
          Proporcione la información básica de su organización. Esta información 
          nos ayudará a contextualizar mejor el análisis y las recomendaciones.
        </p>
      </div>

      <div className="form-grid">
        <div className="form-row">
          <FormField
            label="Nombre de la Organización"
            name="organizationName"
            type="text"
            value={sectionData.organizationName}
            onChange={handleInputChange}
            onBlur={handleBlur}
            placeholder="Ingrese el nombre completo de la organización"
            required
            error={validationErrors.organizationName}
          />
        </div>

        <div className="form-row two-columns">
          <FormField
            label="Tipo de Organización"
            name="organizationType"
            type="select"
            value={sectionData.organizationType}
            onChange={handleInputChange}
            onBlur={handleBlur}
            options={organizationTypes}
            required
            error={validationErrors.organizationType}
          />

          <FormField
            label="Sector Principal"
            name="sector"
            type="select"
            value={sectionData.sector}
            onChange={handleInputChange}
            onBlur={handleBlur}
            options={sectors}
            required
            error={validationErrors.sector}
          />
        </div>

        <div className="form-row">
          <FormField
            label="Descripción de la Organización"
            name="description"
            type="textarea"
            value={sectionData.description}
            onChange={handleInputChange}
            placeholder="Describa brevemente la misión, visión y actividades principales de su organización"
            rows={4}
            helperText="Incluya información sobre los servicios o productos que ofrece y su alcance geográfico"
          />
        </div>

        <div className="form-row three-columns">
          <FormField
            label="Número de Empleados"
            name="employeeCount"
            type="number"
            value={sectionData.employeeCount}
            onChange={handleInputChange}
            onBlur={handleBlur}
            placeholder="0"
            min="1"
            required
            error={validationErrors.employeeCount}
          />

          <FormField
            label="Año de Fundación"
            name="foundingYear"
            type="number"
            value={sectionData.foundingYear}
            onChange={handleInputChange}
            placeholder="YYYY"
            min="1800"
            max={new Date().getFullYear()}
          />

          <FormField
            label="Presupuesto Anual (USD)"
            name="annualBudget"
            type="number"
            value={sectionData.annualBudget}
            onChange={handleInputChange}
            placeholder="0"
            min="0"
            helperText="Aproximado"
          />
        </div>

        <div className="form-row two-columns">
          <FormField
            label="Email de Contacto"
            name="contactEmail"
            type="email"
            value={sectionData.contactEmail}
            onChange={handleInputChange}
            onBlur={handleBlur}
            placeholder="contacto@organizacion.com"
            required
            error={validationErrors.contactEmail}
          />

          <FormField
            label="Teléfono"
            name="phone"
            type="tel"
            value={sectionData.phone}
            onChange={handleInputChange}
            placeholder="+1 (555) 123-4567"
          />
        </div>

        <div className="form-row">
          <FormField
            label="Dirección Principal"
            name="address"
            type="textarea"
            value={sectionData.address}
            onChange={handleInputChange}
            placeholder="Calle, número, ciudad, país"
            rows={2}
          />
        </div>

        <div className="form-row">
          <FormField
            label="Sitio Web"
            name="website"
            type="url"
            value={sectionData.website}
            onChange={handleInputChange}
            placeholder="https://www.organizacion.com"
            helperText="Incluya https:// al inicio"
          />
        </div>

        <div className="form-row">
          <FormField
            name="privacyConsent"
            type="checkbox"
            checked={sectionData.privacyConsent}
            onChange={handleInputChange}
            label="Acepto que la información proporcionada sea utilizada para el análisis organizacional y la generación de recomendaciones, respetando la confidencialidad de los datos"
          />
        </div>
      </div>
    </div>
  );
};

export default Section1;