export const mockData = {
  dimensions: [
    {
      id: 'dim1',
      name: 'Planificación',
      preguntas: [
        {
          id: 'preg1',
          text: '¿Se cuenta con un plan estratégico?',
          puntosDecalogo: [
            {
              id: 'punto1',
              name: 'Punto 1: Planificación estratégica',
              estandaresDNP: [
                {
                  id: 'std1',
                  name: 'Estándar 1.1: Formulación de planes',
                  evidencias: [
                    {
                      id: 'ev1',
                      citacion: 'Plan Nacional de Desarrollo 2018-2022',
                      paginas: '45-67',
                      seccion: 'Capítulo III - Estrategias',
                      contexto: 'Marco normativo para la planificación territorial que establece los lineamientos para la formulación de planes de desarrollo municipal.'
                    },
                    {
                      id: 'ev2',
                      citacion: 'Ley 152 de 1994',
                      paginas: '12-25',
                      seccion: 'Artículos 5-8',
                      contexto: 'Normativa que regula los procedimientos para la elaboración y aprobación de planes de desarrollo.'
                    }
                  ]
                }
              ]
            }
          ]
        },
        {
          id: 'preg2',
          text: '¿Se realizan diagnósticos territoriales?',
          puntosDecalogo: [
            {
              id: 'punto2',
              name: 'Punto 2: Diagnóstico territorial',
              estandaresDNP: [
                {
                  id: 'std2',
                  name: 'Estándar 2.1: Metodologías de diagnóstico',
                  evidencias: [
                    {
                      id: 'ev3',
                      citacion: 'Guía para la elaboración de diagnósticos territoriales - DNP',
                      paginas: '78-95',
                      seccion: 'Metodología FODA',
                      contexto: 'Herramientas técnicas para el análisis de fortalezas, debilidades, oportunidades y amenazas del territorio.'
                    }
                  ]
                }
              ]
            }
          ]
        }
      ]
    },
    {
      id: 'dim2',
      name: 'Ejecución',
      preguntas: [
        {
          id: 'preg3',
          text: '¿Se implementan los proyectos según cronograma?',
          puntosDecalogo: [
            {
              id: 'punto3',
              name: 'Punto 3: Gestión de proyectos',
              estandaresDNP: [
                {
                  id: 'std3',
                  name: 'Estándar 3.1: Seguimiento y control',
                  evidencias: [
                    {
                      id: 'ev4',
                      citacion: 'Manual de gestión de proyectos territoriales',
                      paginas: '120-145',
                      seccion: 'Capítulo V - Monitoreo',
                      contexto: 'Procedimientos establecidos para el seguimiento continuo de la ejecución de proyectos de desarrollo territorial.'
                    }
                  ]
                }
              ]
            }
          ]
        }
      ]
    }
  ]
};