# Sistema de Evaluación Organizacional

Una aplicación web integrada que combina formularios multi-sección con un dashboard de evidencias para análisis organizacional comprehensivo.

## 🚀 Características Principales

### 📋 Sistema de Formularios Multi-Sección
- **8 secciones integradas** con validación en tiempo real
- **Navegación intuitiva** con indicador de progreso visual
- **Gestión de estado centralizada** que preserva datos entre secciones
- **Validación automática** y retroalimentación al usuario
- **Guardado automático** opcional cada 30 segundos

### 📊 Dashboard de Evidencias
- **Visualización jerárquica** de dimensiones, preguntas y estándares DNP
- **Sistema de filtrado avanzado** por múltiples criterios
- **Búsqueda en tiempo real** con resaltado de resultados
- **Modales de detalles** para evidencias individuales
- **Navegación breadcrumb** para orientación contextual

### 🎨 Sistema de Diseño Unificado
- **Tema consistente** aplicado en toda la aplicación
- **Componentes reutilizables** con props configurables
- **Responsive design** optimizado para móviles y escritorio
- **Transiciones suaves** y efectos de hover profesionales
- **Accesibilidad mejorada** con roles ARIA y navegación por teclado

### ⚡ Arquitectura Técnica
- **Context API** para gestión de estado global
- **Reducers** para actualizaciones predecibles del estado
- **Hooks personalizados** para lógica reutilizable
- **Lazy loading** para optimización de rendimiento
- **Error boundaries** para manejo robusto de errores

## 📁 Estructura del Proyecto

```
src/
├── components/
│   ├── common/           # Componentes reutilizables
│   │   ├── LoadingSpinner.jsx
│   │   └── ProgressIndicator.jsx
│   ├── forms/           # Componentes de formulario
│   │   └── FormField.jsx
│   ├── navigation/      # Componentes de navegación
│   │   └── SectionNavigator.jsx
│   ├── sections/        # Secciones del formulario
│   │   ├── Section1.jsx (Información General)
│   │   ├── Section2.jsx (Contexto Organizacional)
│   │   ├── Section3.jsx (Planificación Estratégica)
│   │   └── ... (Secciones 4-8 pendientes)
│   ├── Dashboard.jsx    # Dashboard de evidencias
│   └── MainApplication.jsx
├── context/
│   └── AppContext.jsx   # Estado global de la aplicación
├── data/
│   └── mockData.js      # Datos de ejemplo
└── utils/
    └── filterUtils.js   # Utilidades para filtrado
```

## 🛠️ Tecnologías Utilizadas

- **React 18.2** - Biblioteca principal de UI
- **Lucide React** - Iconografía moderna y consistente
- **CSS Modules** - Estilos modulares y mantenibles
- **Context API + Reducers** - Gestión de estado sin bibliotecas externas
- **React Testing Library** - Testing integral de componentes

## 🚀 Instalación y Uso

### Instalación
```bash
npm install
```

### Desarrollo
```bash
npm start
```
Abre [http://localhost:3000](http://localhost:3000) en el navegador.

### Testing
```bash
npm test
```

### Build de Producción
```bash
npm run build
```

### Linting
```bash
npm run lint
```

## 📋 Secciones del Formulario

### 1. Información General ✅
- Datos básicos de la organización
- Contacto y ubicación
- Sector y tipo organizacional
- Validación de campos requeridos

### 2. Contexto Organizacional ✅
- Cultura organizacional
- Estilo de liderazgo
- Comunicación interna
- Ambiente laboral

### 3. Planificación Estratégica ✅
- Proceso de planificación
- Misión y visión
- Objetivos estratégicos
- Análisis del entorno

### 4-8. Secciones Pendientes 🚧
- Recursos y Capacidades
- Procesos Operativos
- Evaluación y Control
- Innovación y Mejora
- Resultados e Impacto

## 🎯 Funcionalidades del Dashboard

### Filtrado Inteligente
- **Por dimensión**: Planificación, Ejecución, etc.
- **Por pregunta**: Filtros específicos por criterio
- **Por punto del decálogo**: Estándares organizacionales
- **Por estándar DNP**: Normativas específicas
- **Búsqueda textual**: En tiempo real con resaltado

### Navegación Contextual
- **Vista jerárquica**: Estructura anidada de datos
- **Vista de evidencias**: Lista detallada con filtros aplicados
- **Breadcrumbs**: Navegación contextual clara
- **Indicadores visuales**: Estado y progreso en tiempo real

### Interacciones Avanzadas
- **Modales de detalle**: Información completa de evidencias
- **Hover effects**: Retroalimentación visual inmediata
- **Transiciones suaves**: Experiencia de usuario fluida
- **Estados de carga**: Indicadores claros de procesamiento

## 🔧 Configuración y Personalización

### Temas
El sistema incluye un sistema de temas CSS variables que permite personalización fácil:

```css
.main-application.theme-default {
  --primary-color: #3b82f6;
  --secondary-color: #6b7280;
  --success-color: #10b981;
  --warning-color: #f59e0b;
  --error-color: #ef4444;
}
```

### Validaciones
Las validaciones se configuran por sección en los componentes correspondientes, incluyendo:
- Campos requeridos
- Formatos específicos (email, teléfono)
- Rangos numéricos
- Longitud de texto

### Estado de la Aplicación
El estado se gestiona centralmente y incluye:
- Datos de formulario por sección
- Estado de navegación
- Errores y validaciones
- Preferencias de usuario
- Datos del dashboard

## 📝 Próximos Pasos

1. **Completar secciones 4-8** del formulario con sus respectivas validaciones
2. **Implementar persistencia** de datos (localStorage o API)
3. **Añadir exportación** de datos en múltiples formatos
4. **Integrar analytics** para seguimiento de uso
5. **Implementar notificaciones** push para recordatorios
6. **Optimizar performance** con React.memo y useMemo
7. **Añadir tests E2E** con Cypress o Playwright

## 🤝 Contribución

1. Fork del proyecto
2. Crear rama feature (`git checkout -b feature/AmazingFeature`)
3. Commit cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abrir Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para detalles.

---

**Desarrollado con ❤️ para mejorar la evaluación organizacional**