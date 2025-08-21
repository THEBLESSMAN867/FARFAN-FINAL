import React from 'react';
import { AlertCircle } from 'lucide-react';
import './FormField.css';

const FormField = ({
  label,
  name,
  type = 'text',
  value,
  onChange,
  onBlur,
  placeholder,
  required = false,
  disabled = false,
  error,
  helperText,
  options = [],
  rows = 3,
  className = '',
  ...props
}) => {
  const fieldId = `field-${name}`;

  const renderInput = () => {
    switch (type) {
      case 'textarea':
        return (
          <textarea
            id={fieldId}
            name={name}
            value={value || ''}
            onChange={onChange}
            onBlur={onBlur}
            placeholder={placeholder}
            required={required}
            disabled={disabled}
            rows={rows}
            className={`form-textarea ${error ? 'error' : ''}`}
            {...props}
          />
        );

      case 'select':
        return (
          <select
            id={fieldId}
            name={name}
            value={value || ''}
            onChange={onChange}
            onBlur={onBlur}
            required={required}
            disabled={disabled}
            className={`form-select ${error ? 'error' : ''}`}
            {...props}
          >
            <option value="">{placeholder || 'Seleccionar...'}</option>
            {options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        );

      case 'checkbox':
        return (
          <div className="checkbox-wrapper">
            <input
              id={fieldId}
              name={name}
              type="checkbox"
              checked={value || false}
              onChange={onChange}
              onBlur={onBlur}
              required={required}
              disabled={disabled}
              className={`form-checkbox ${error ? 'error' : ''}`}
              {...props}
            />
            <label htmlFor={fieldId} className="checkbox-label">
              {label}
            </label>
          </div>
        );

      case 'radio':
        return (
          <div className="radio-group">
            {options.map((option) => (
              <div key={option.value} className="radio-wrapper">
                <input
                  id={`${fieldId}-${option.value}`}
                  name={name}
                  type="radio"
                  value={option.value}
                  checked={value === option.value}
                  onChange={onChange}
                  onBlur={onBlur}
                  required={required}
                  disabled={disabled}
                  className={`form-radio ${error ? 'error' : ''}`}
                  {...props}
                />
                <label htmlFor={`${fieldId}-${option.value}`} className="radio-label">
                  {option.label}
                </label>
              </div>
            ))}
          </div>
        );

      default:
        return (
          <input
            id={fieldId}
            name={name}
            type={type}
            value={value || ''}
            onChange={onChange}
            onBlur={onBlur}
            placeholder={placeholder}
            required={required}
            disabled={disabled}
            className={`form-input ${error ? 'error' : ''}`}
            {...props}
          />
        );
    }
  };

  return (
    <div className={`form-field ${type === 'checkbox' ? 'checkbox-field' : ''} ${className}`}>
      {label && type !== 'checkbox' && (
        <label htmlFor={fieldId} className="form-label">
          {label}
          {required && <span className="required-asterisk">*</span>}
        </label>
      )}
      
      {renderInput()}
      
      {error && (
        <div className="field-error">
          <AlertCircle size={14} />
          <span>{error}</span>
        </div>
      )}
      
      {helperText && !error && (
        <div className="field-helper">
          {helperText}
        </div>
      )}
    </div>
  );
};

export default FormField;