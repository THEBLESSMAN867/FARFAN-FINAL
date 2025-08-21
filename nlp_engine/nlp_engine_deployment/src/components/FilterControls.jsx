import React from 'react';
import { Search, Filter } from 'lucide-react';

const FilterControls = ({ 
  filters, 
  onFilterChange, 
  onSearchChange,
  searchTerm,
  dimensionOptions = [],
  preguntaOptions = [],
  puntoDecalogoOptions = [],
  estandarDNPOptions = []
}) => {
  return (
    <div className="filter-controls">
      <div className="search-section">
        <div className="search-box">
          <Search className="search-icon" size={20} />
          <input
            type="text"
            placeholder="Buscar en evidencias..."
            value={searchTerm}
            onChange={(e) => onSearchChange(e.target.value)}
            className="search-input"
          />
        </div>
      </div>

      <div className="filters-section">
        <div className="filter-header">
          <Filter size={20} />
          <span>Filtros</span>
        </div>
        
        <div className="filter-grid">
          <div className="filter-group">
            <label htmlFor="dimension-filter">Dimensión</label>
            <select
              id="dimension-filter"
              value={filters.dimension}
              onChange={(e) => onFilterChange('dimension', e.target.value)}
              className="filter-select"
            >
              <option value="">Todas las dimensiones</option>
              {dimensionOptions.map(option => (
                <option key={option.id} value={option.id}>
                  {option.name}
                </option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <label htmlFor="pregunta-filter">Pregunta</label>
            <select
              id="pregunta-filter"
              value={filters.pregunta}
              onChange={(e) => onFilterChange('pregunta', e.target.value)}
              className="filter-select"
            >
              <option value="">Todas las preguntas</option>
              {preguntaOptions.map(option => (
                <option key={option.id} value={option.id}>
                  {option.text}
                </option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <label htmlFor="punto-filter">Punto del Decálogo</label>
            <select
              id="punto-filter"
              value={filters.puntoDecalogo}
              onChange={(e) => onFilterChange('puntoDecalogo', e.target.value)}
              className="filter-select"
            >
              <option value="">Todos los puntos</option>
              {puntoDecalogoOptions.map(option => (
                <option key={option.id} value={option.id}>
                  {option.name}
                </option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <label htmlFor="estandar-filter">Estándar DNP</label>
            <select
              id="estandar-filter"
              value={filters.estandarDNP}
              onChange={(e) => onFilterChange('estandarDNP', e.target.value)}
              className="filter-select"
            >
              <option value="">Todos los estándares</option>
              {estandarDNPOptions.map(option => (
                <option key={option.id} value={option.id}>
                  {option.name}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>
    </div>
  );
};

export default FilterControls;