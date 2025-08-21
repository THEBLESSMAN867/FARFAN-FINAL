export const extractFilterOptions = (data) => {
  const dimensions = data.map(dim => ({ id: dim.id, name: dim.name }));
  
  const preguntas = [];
  const puntosDecalogo = [];
  const estandaresDNP = [];

  data.forEach(dimension => {
    dimension.preguntas?.forEach(pregunta => {
      preguntas.push({ id: pregunta.id, text: pregunta.text });
      
      pregunta.puntosDecalogo?.forEach(punto => {
        if (!puntosDecalogo.find(p => p.id === punto.id)) {
          puntosDecalogo.push({ id: punto.id, name: punto.name });
        }
        
        punto.estandaresDNP?.forEach(estandar => {
          if (!estandaresDNP.find(e => e.id === estandar.id)) {
            estandaresDNP.push({ id: estandar.id, name: estandar.name });
          }
        });
      });
    });
  });

  return {
    dimensions,
    preguntas,
    puntosDecalogo,
    estandaresDNP
  };
};

export const filterData = (data, filters, searchTerm) => {
  let filteredData = JSON.parse(JSON.stringify(data)); // Deep clone

  // Apply hierarchical filters
  filteredData = filteredData.filter(dimension => {
    if (filters.dimension && dimension.id !== filters.dimension) {
      return false;
    }

    dimension.preguntas = dimension.preguntas?.filter(pregunta => {
      if (filters.pregunta && pregunta.id !== filters.pregunta) {
        return false;
      }

      pregunta.puntosDecalogo = pregunta.puntosDecalogo?.filter(punto => {
        if (filters.puntoDecalogo && punto.id !== filters.puntoDecalogo) {
          return false;
        }

        punto.estandaresDNP = punto.estandaresDNP?.filter(estandar => {
          if (filters.estandarDNP && estandar.id !== filters.estandarDNP) {
            return false;
          }

          // Apply search term filter
          if (searchTerm) {
            const searchLower = searchTerm.toLowerCase();
            estandar.evidencias = estandar.evidencias?.filter(evidencia => {
              return (
                evidencia.citacion?.toLowerCase().includes(searchLower) ||
                evidencia.contexto?.toLowerCase().includes(searchLower) ||
                evidencia.seccion?.toLowerCase().includes(searchLower) ||
                evidencia.paginas?.toLowerCase().includes(searchLower)
              );
            });
          }

          return estandar.evidencias && estandar.evidencias.length > 0;
        });

        return punto.estandaresDNP && punto.estandaresDNP.length > 0;
      });

      return pregunta.puntosDecalogo && pregunta.puntosDecalogo.length > 0;
    });

    return dimension.preguntas && dimension.preguntas.length > 0;
  });

  return filteredData;
};

export const getAllEvidences = (data) => {
  const evidences = [];
  
  data.forEach(dimension => {
    dimension.preguntas?.forEach(pregunta => {
      pregunta.puntosDecalogo?.forEach(punto => {
        punto.estandaresDNP?.forEach(estandar => {
          estandar.evidencias?.forEach(evidencia => {
            evidences.push({
              ...evidencia,
              dimensionName: dimension.name,
              preguntaText: pregunta.text,
              puntoName: punto.name,
              estandarName: estandar.name,
              dimensionId: dimension.id,
              preguntaId: pregunta.id,
              puntoId: punto.id,
              estandarId: estandar.id
            });
          });
        });
      });
    });
  });

  return evidences;
};

export const buildBreadcrumbs = (navigationPath) => {
  return navigationPath.map((item, index) => ({
    id: item.id,
    name: item.name || item.text,
    type: item.type,
    level: index
  }));
};