import React from 'react';
import { FileText, BookOpen, MapPin, MessageCircle, ExternalLink } from 'lucide-react';

const EvidenceCard = ({ evidence, onViewDetails, compact = false }) => {
  const handleCardClick = () => {
    onViewDetails(evidence);
  };

  if (compact) {
    return (
      <div className="evidence-card compact" onClick={handleCardClick}>
        <div className="evidence-card-header">
          <FileText size={16} />
          <h4 className="evidence-title">{evidence.citacion}</h4>
          <ExternalLink size={14} className="view-details-icon" />
        </div>
        <div className="evidence-meta">
          <span className="evidence-pages">Págs: {evidence.paginas}</span>
        </div>
      </div>
    );
  }

  return (
    <div className="evidence-card" onClick={handleCardClick}>
      <div className="evidence-card-header">
        <div className="evidence-icon">
          <FileText size={20} />
        </div>
        <div className="evidence-header-content">
          <h4 className="evidence-title">{evidence.citacion}</h4>
          <ExternalLink size={16} className="view-details-icon" />
        </div>
      </div>

      <div className="evidence-card-body">
        <div className="evidence-details">
          <div className="evidence-detail-item">
            <BookOpen size={16} />
            <span className="detail-label">Páginas:</span>
            <span className="detail-value">{evidence.paginas}</span>
          </div>

          <div className="evidence-detail-item">
            <MapPin size={16} />
            <span className="detail-label">Sección:</span>
            <span className="detail-value">{evidence.seccion}</span>
          </div>
        </div>

        {evidence.contexto && (
          <div className="evidence-context">
            <MessageCircle size={16} />
            <p className="context-text">{evidence.contexto}</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default EvidenceCard;