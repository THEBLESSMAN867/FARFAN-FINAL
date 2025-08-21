import React from 'react';
import { X, FileText, BookOpen, MapPin, MessageCircle, Copy, Check } from 'lucide-react';

const EvidenceModal = ({ evidence, isOpen, onClose }) => {
  const [copiedField, setCopiedField] = React.useState('');

  const handleCopy = async (text, field) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedField(field);
      setTimeout(() => setCopiedField(''), 2000);
    } catch (err) {
      console.error('Failed to copy text: ', err);
    }
  };

  const CopyButton = ({ text, field }) => (
    <button
      className="copy-button"
      onClick={(e) => {
        e.stopPropagation();
        handleCopy(text, field);
      }}
      title="Copiar al portapapeles"
    >
      {copiedField === field ? (
        <Check size={16} className="copy-success" />
      ) : (
        <Copy size={16} />
      )}
    </button>
  );

  if (!isOpen || !evidence) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="evidence-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-title">
            <FileText size={24} />
            <h2>Detalle de Evidencia</h2>
          </div>
          <button className="modal-close" onClick={onClose}>
            <X size={24} />
          </button>
        </div>

        <div className="modal-body">
          <div className="evidence-field">
            <div className="field-header">
              <div className="field-label">
                <FileText size={18} />
                <span>Citación</span>
              </div>
              <CopyButton text={evidence.citacion} field="citacion" />
            </div>
            <div className="field-content primary">
              {evidence.citacion}
            </div>
          </div>

          <div className="evidence-fields-grid">
            <div className="evidence-field">
              <div className="field-header">
                <div className="field-label">
                  <BookOpen size={16} />
                  <span>Páginas</span>
                </div>
                <CopyButton text={evidence.paginas} field="paginas" />
              </div>
              <div className="field-content">
                {evidence.paginas}
              </div>
            </div>

            <div className="evidence-field">
              <div className="field-header">
                <div className="field-label">
                  <MapPin size={16} />
                  <span>Sección</span>
                </div>
                <CopyButton text={evidence.seccion} field="seccion" />
              </div>
              <div className="field-content">
                {evidence.seccion}
              </div>
            </div>
          </div>

          {evidence.contexto && (
            <div className="evidence-field">
              <div className="field-header">
                <div className="field-label">
                  <MessageCircle size={18} />
                  <span>Contexto</span>
                </div>
                <CopyButton text={evidence.contexto} field="contexto" />
              </div>
              <div className="field-content context">
                {evidence.contexto}
              </div>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button className="button secondary" onClick={onClose}>
            Cerrar
          </button>
        </div>
      </div>
    </div>
  );
};

export default EvidenceModal;