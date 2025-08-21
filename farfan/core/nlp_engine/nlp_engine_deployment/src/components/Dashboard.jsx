import React, { useState, useMemo } from 'react';
import FilterControls from './FilterControls';
import BreadcrumbNavigation from './BreadcrumbNavigation';
import HierarchyNavigation from './HierarchyNavigation';
import EvidenceCard from './EvidenceCard';
import EvidenceModal from './EvidenceModal';
import { extractFilterOptions, filterData, getAllEvidences, buildBreadcrumbs } from '../utils/filterUtils';

const Dashboard = ({ data }) => {
  const [filters, setFilters] = useState({
    dimension: '',
    pregunta: '',
    puntoDecalogo: '',
    estandarDNP: ''
  });
  const [searchTerm, setSearchTerm] = useState('');
  const [navigationPath, setNavigationPath] = useState([]);
  const [expandedHierarchyItems, setExpandedHierarchyItems] = useState([]);
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [viewMode, setViewMode] = useState('hierarchy'); // 'hierarchy' or 'evidence'

  const filterOptions = useMemo(() => extractFilterOptions(data), [data]);
  const filteredData = useMemo(() => filterData(data, filters, searchTerm), [data, filters, searchTerm]);
  const allEvidences = useMemo(() => getAllEvidences(filteredData), [filteredData]);
  const breadcrumbs = useMemo(() => buildBreadcrumbs(navigationPath), [navigationPath]);

  const handleFilterChange = (filterType, value) => {
    setFilters(prev => ({ ...prev, [filterType]: value }));
    setNavigationPath([]);
    setViewMode('hierarchy');
  };

  const handleSearchChange = (term) => {
    setSearchTerm(term);
    if (term.trim()) {
      setViewMode('evidence');
    }
  };

  const handleHierarchyItemSelect = (item, type, path) => {
    const newNavigationItem = { ...item, type };
    setNavigationPath(prev => {
      const newPath = [...prev];
      const currentLevel = path.length - 1;
      newPath[currentLevel] = newNavigationItem;
      return newPath.slice(0, currentLevel + 1);
    });

    if (type === 'estandarDNP') {
      setViewMode('evidence');
    }
  };

  const handleToggleHierarchyExpanded = (pathKey) => {
    setExpandedHierarchyItems(prev => 
      prev.includes(pathKey) 
        ? prev.filter(item => item !== pathKey)
        : [...prev, pathKey]
    );
  };

  const handleBreadcrumbNavigation = (newPath) => {
    setNavigationPath(newPath);
    if (newPath.length === 0) {
      setViewMode('hierarchy');
    }
  };

  const handleViewEvidenceDetails = (evidence) => {
    setSelectedEvidence(evidence);
    setIsModalOpen(true);
  };

  const handleCloseModal = () => {
    setIsModalOpen(false);
    setSelectedEvidence(null);
  };

  const getFilteredEvidencesForCurrentPath = () => {
    if (navigationPath.length === 0) {
      return allEvidences;
    }

    return allEvidences.filter(evidence => {
      return navigationPath.every(pathItem => {
        switch (pathItem.type) {
          case 'dimension':
            return evidence.dimensionId === pathItem.id;
          case 'pregunta':
            return evidence.preguntaId === pathItem.id;
          case 'puntoDecalogo':
            return evidence.puntoId === pathItem.id;
          case 'estandarDNP':
            return evidence.estandarId === pathItem.id;
          default:
            return true;
        }
      });
    });
  };

  const currentEvidences = getFilteredEvidencesForCurrentPath();

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h1>Dashboard de Evidencias DNP</h1>
        <div className="view-mode-controls">
          <button 
            className={`view-mode-btn ${viewMode === 'hierarchy' ? 'active' : ''}`}
            onClick={() => setViewMode('hierarchy')}
          >
            Estructura
          </button>
          <button 
            className={`view-mode-btn ${viewMode === 'evidence' ? 'active' : ''}`}
            onClick={() => setViewMode('evidence')}
          >
            Evidencias ({currentEvidences.length})
          </button>
        </div>
      </div>

      <FilterControls
        filters={filters}
        onFilterChange={handleFilterChange}
        onSearchChange={handleSearchChange}
        searchTerm={searchTerm}
        dimensionOptions={filterOptions.dimensions}
        preguntaOptions={filterOptions.preguntas}
        puntoDecalogoOptions={filterOptions.puntosDecalogo}
        estandarDNPOptions={filterOptions.estandaresDNP}
      />

      {navigationPath.length > 0 && (
        <BreadcrumbNavigation
          breadcrumbs={breadcrumbs}
          onNavigate={handleBreadcrumbNavigation}
        />
      )}

      <div className="dashboard-content">
        {viewMode === 'hierarchy' ? (
          <div className="hierarchy-view">
            <HierarchyNavigation
              data={filteredData}
              onItemSelect={handleHierarchyItemSelect}
              expandedItems={expandedHierarchyItems}
              onToggleExpanded={handleToggleHierarchyExpanded}
            />
          </div>
        ) : (
          <div className="evidence-view">
            <div className="evidence-grid">
              {currentEvidences.length > 0 ? (
                currentEvidences.map(evidence => (
                  <EvidenceCard
                    key={evidence.id}
                    evidence={evidence}
                    onViewDetails={handleViewEvidenceDetails}
                  />
                ))
              ) : (
                <div className="no-results">
                  <p>No se encontraron evidencias con los filtros aplicados.</p>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      <EvidenceModal
        evidence={selectedEvidence}
        isOpen={isModalOpen}
        onClose={handleCloseModal}
      />
    </div>
  );
};

export default Dashboard;