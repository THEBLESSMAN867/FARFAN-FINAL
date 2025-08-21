# Analyst User Manual

## Overview

This manual provides comprehensive guidance for analysts using the NLP Engine system to upload, process, and analyze strategic plans. The system provides automated scoring across multiple dimensions, Decálogo alignment assessment, and detailed evidence traceability.

## Getting Started

### System Requirements

**Browser Compatibility:**
- Chrome 90+ (Recommended)
- Firefox 88+
- Safari 14+
- Edge 90+

**Account Setup:**
1. Request access from your system administrator
2. Receive login credentials via secure email
3. Complete initial profile setup
4. Verify document upload permissions

### First-Time Login

1. Navigate to the system URL provided by your administrator
2. Enter your username and password
3. Complete two-factor authentication if enabled
4. Review the data handling agreement
5. Take the optional system tour for new users

## Document Upload and Processing

### Supported File Formats

**Primary Formats:**
- PDF (.pdf) - Most common, full support for text extraction
- Microsoft Word (.docx) - Native format support
- Plain Text (.txt) - Direct processing, fastest upload

**File Size Limits:**
- Maximum file size: 50MB
- Recommended size: Under 10MB for optimal processing speed
- Batch uploads: Up to 10 files simultaneously

### Upload Process

#### Step 1: Access Upload Interface

1. Click "Upload Documents" from the main dashboard
2. Select "Single Upload" or "Batch Upload" mode
3. Choose the appropriate analysis template (if multiple available)

#### Step 2: File Selection and Validation

```
Upload Interface Layout:
┌─────────────────────────────────────────────────────┐
│ [Drag & Drop Area]                                  │
│ "Drop files here or click to browse"               │
│                                                     │
│ ✓ Supported: PDF, DOCX, TXT                       │
│ ✓ Max size: 50MB per file                         │
│ ✓ Max files: 10 per batch                         │
└─────────────────────────────────────────────────────┘

File Validation Checklist:
☐ File format supported
☐ File size within limits  
☐ File not password protected
☐ Document contains extractable text
☐ Filename follows naming conventions
```

**Naming Conventions:**
- Use descriptive names: `Strategic_Plan_2024_Department_Name.pdf`
- Avoid special characters: `@#$%^&*()`
- Include version numbers: `_v1.0`, `_v2.1`
- Use underscores instead of spaces

#### Step 3: Document Metadata

**Required Fields:**
- **Document Title**: Descriptive name for internal reference
- **Organization/Department**: Source of the strategic plan
- **Plan Period**: Start and end dates (YYYY-MM-DD format)
- **Document Type**: Strategic Plan, Action Plan, Policy Document
- **Priority Level**: High, Medium, Low (affects processing queue)

**Optional Fields:**
- **Tags**: Comma-separated keywords for categorization
- **Notes**: Additional context for analysis
- **Reference Documents**: Links to related materials
- **Responsible Analyst**: Assign to specific team member

#### Step 4: Processing Configuration

**Analysis Settings:**
- **Scoring Dimensions**: Select which dimensions to analyze
  - Quality Assessment
  - Feasibility Analysis  
  - Impact Evaluation
  - Resource Alignment
- **Decálogo Comparison**: Enable/disable alignment scoring
- **Evidence Detail Level**: Minimal, Standard, Comprehensive
- **Language Settings**: Auto-detect or specify document language

**Processing Options:**
- **Priority Processing**: Faster processing for urgent documents
- **Batch Processing**: Process multiple documents together
- **Scheduled Processing**: Delay processing to off-peak hours
- **Notification Settings**: Email alerts for completion

#### Step 5: Review and Submit

1. Review all uploaded files and metadata
2. Verify processing configuration settings
3. Estimate processing time based on document size
4. Click "Start Processing" to begin analysis
5. Note the Job ID for tracking purposes

### Processing Status Monitoring

**Processing Stages:**
1. **Queued**: Document waiting in processing queue
2. **Parsing**: Text extraction and validation
3. **NLP Analysis**: Natural language processing
4. **Vector Generation**: Creating semantic embeddings
5. **Scoring**: Dimensional analysis and Decálogo matching
6. **Report Generation**: Creating visualizations and reports
7. **Complete**: Analysis finished, results available

**Status Dashboard:**
```
Processing Status: Strategic_Plan_2024_Finance.pdf
─────────────────────────────────────────────────────
✓ Upload Complete      [████████████████████] 100%
✓ Text Extraction      [████████████████████] 100% 
✓ NLP Processing       [████████████████████] 100%
✓ Vector Generation    [████████████████████] 100%
⏳ Scoring Analysis    [████████████████░░░░] 80%
⌛ Report Generation   [░░░░░░░░░░░░░░░░░░░░] 0%

Estimated completion: 15 minutes
Last updated: 2024-01-15 14:23:47 UTC
```

### Error Handling and Troubleshooting

**Common Upload Errors:**

*Error: "File format not supported"*
- **Cause**: Unsupported file type or corrupted file
- **Solution**: Convert to PDF, DOCX, or TXT format
- **Prevention**: Check file extension before upload

*Error: "Text extraction failed"*
- **Cause**: Scanned PDF or image-based document
- **Solution**: Use OCR tools before upload or request text-based version
- **Alternative**: Manual text extraction and .txt file upload

*Error: "Document too large"*
- **Cause**: File exceeds 50MB limit
- **Solution**: Compress PDF or split into sections
- **Contact**: System admin for limit increase if needed

*Error: "Processing timeout"*
- **Cause**: Complex document or system overload
- **Solution**: Retry during off-peak hours
- **Alternative**: Use batch processing mode

## Interpreting Scoring Results

### Scoring Dimensions Overview

The system evaluates documents across four primary dimensions:

#### 1. Quality Assessment (Weight: 30%)

**What it measures:**
- Clarity and coherence of strategic objectives
- Specificity of goals and targets
- Logical structure and organization
- Completeness of strategic elements

**Scoring Scale:**
- **90-100**: Exceptional quality, comprehensive and well-structured
- **80-89**: High quality, minor gaps in clarity or structure
- **70-79**: Good quality, some areas need improvement
- **60-69**: Adequate quality, several improvement areas
- **Below 60**: Poor quality, major revision needed

**Interpretation Examples:**
```
Quality Score: 85/100 
─────────────────────
Strong Points:
• Clear strategic objectives (95%)
• Well-defined success metrics (88%)
• Logical document structure (82%)

Improvement Areas:
• Risk assessment detail (65%)
• Stakeholder engagement plan (70%)
```

#### 2. Feasibility Analysis (Weight: 20%)

**What it measures:**
- Realistic timeline assessments
- Resource requirement clarity
- Implementation pathway definition
- Risk identification and mitigation

**Key Indicators:**
- **Timeline Realism**: Are proposed timelines achievable?
- **Resource Allocation**: Are required resources identified and available?
- **Implementation Steps**: Are concrete steps provided?
- **Risk Management**: Are potential challenges addressed?

**Score Interpretation:**
- **High (80+)**: Highly feasible with clear implementation path
- **Medium (60-79)**: Feasible with some challenges to address
- **Low (Below 60)**: Significant feasibility concerns

#### 3. Impact Evaluation (Weight: 30%)

**What it measures:**
- Potential positive outcomes and benefits
- Scope of influence and reach
- Alignment with organizational priorities
- Measurability of expected results

**Impact Categories:**
- **Direct Impact**: Immediate effects on target areas
- **Indirect Impact**: Secondary effects and spillovers
- **Long-term Impact**: Sustained effects over time
- **Stakeholder Impact**: Effects on different stakeholder groups

**Evidence Sources:**
- Quantitative projections and targets
- Qualitative benefit descriptions
- Historical precedent references
- Stakeholder needs alignment

#### 4. Resource Alignment (Weight: 20%)

**What it measures:**
- Budget allocation appropriateness
- Human resource requirements
- Technology and infrastructure needs
- External partnership requirements

**Alignment Factors:**
- **Budget Sufficiency**: Are allocated funds adequate?
- **Skill Availability**: Do teams have required capabilities?
- **Infrastructure Readiness**: Are systems and tools available?
- **Partnership Clarity**: Are external relationships defined?

### Decálogo Alignment Scoring

The Decálogo represents ten key principles for effective strategic planning. The system measures alignment across these principles:

#### Decálogo Principles

1. **Strategic Vision Clarity**
   - Clear articulation of future state
   - Inspiring and motivational language
   - Stakeholder communication effectiveness

2. **Stakeholder Engagement**
   - Comprehensive stakeholder identification
   - Engagement strategy definition
   - Feedback incorporation mechanisms

3. **Data-Driven Decision Making**
   - Evidence-based analysis
   - Performance metrics definition
   - Monitoring and evaluation frameworks

4. **Innovation and Adaptability**
   - Innovation initiatives inclusion
   - Change management preparation
   - Flexibility mechanisms

5. **Sustainability Focus**
   - Long-term perspective
   - Environmental considerations
   - Social responsibility integration

6. **Risk Management**
   - Comprehensive risk assessment
   - Mitigation strategies
   - Contingency planning

7. **Resource Optimization**
   - Efficient resource allocation
   - Cost-benefit analysis
   - Resource sharing opportunities

8. **Implementation Readiness**
   - Detailed action plans
   - Timeline specifications
   - Responsibility assignments

9. **Collaboration and Partnerships**
   - Partnership opportunities
   - Collaboration frameworks
   - Knowledge sharing mechanisms

10. **Continuous Improvement**
    - Learning and development focus
    - Feedback loops
    - Iterative improvement processes

#### Alignment Scoring Methodology

**Scoring Process:**
1. **Text Analysis**: NLP identifies relevant content for each principle
2. **Similarity Matching**: Vector search finds principle-related passages
3. **Evidence Scoring**: Algorithmic assessment of alignment strength
4. **Human Validation**: Optional analyst review and adjustment

**Alignment Levels:**
- **Strong Alignment (80-100%)**: Comprehensive coverage, detailed implementation
- **Moderate Alignment (60-79%)**: Good coverage, some details missing
- **Weak Alignment (40-59%)**: Limited coverage, significant gaps
- **No Alignment (0-39%)**: Minimal or no relevant content

**Overall Decálogo Score Calculation:**
```
Total Score = Σ(Principle Score × Principle Weight)

Example:
Strategic Vision (85%) × 0.12 = 10.2
Stakeholder Engagement (78%) × 0.11 = 8.58
Data-Driven Decisions (92%) × 0.10 = 9.2
...
Total Decálogo Score = 78.5%
```

## Dashboard Navigation

### Main Dashboard Layout

```
┌─────────────────────────────────────────────────────────────────┐
│ NLP Engine Dashboard                    [User] [Settings] [Help] │
├─────────────────────────────────────────────────────────────────┤
│ Quick Actions:  [Upload] [View Reports] [Batch Process] [Export]│
├─────────────────────────────────────────────────────────────────┤
│ ┌─────────────────────┐ ┌─────────────────────┐ ┌─────────────────┐ │
│ │   Documents         │ │   Processing        │ │   Recent        │ │
│ │   Total: 247        │ │   Queue: 12         │ │   Activity      │ │
│ │   This Month: 23    │ │   In Progress: 5    │ │                 │ │
│ │   Avg Score: 78.5   │ │   Completed: 3      │ │   [Activity     │ │
│ └─────────────────────┘ └─────────────────────┘ │    Feed]        │ │
│                                                 └─────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│                     Document Library                            │
│ [Filter] [Search] [Sort] [Columns] [Export]                     │
│ ┌───┬──────────────┬──────────┬────────┬─────────┬──────────────┐ │
│ │ ☐ │ Document     │ Upload   │ Status │ Score   │ Actions      │ │
│ │───┼──────────────┼──────────┼────────┼─────────┼──────────────│ │
│ │ ☐ │ Plan_2024... │ Jan 15   │ Done   │ 78.5    │ [View][Edit] │ │
│ │ ☐ │ Strategy_... │ Jan 14   │ Process│ --      │ [Cancel]     │ │
│ │ ☐ │ Action_Pl... │ Jan 12   │ Done   │ 82.1    │ [View][Edit] │ │
│ └───┴──────────────┴──────────┴────────┴─────────┴──────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Document Library Features

#### Search and Filtering

**Search Capabilities:**
- **Full-text search**: Search within document content
- **Metadata search**: Search by title, tags, organization
- **Advanced search**: Combine multiple criteria
- **Saved searches**: Store frequently used search queries

**Filter Options:**
- **Date Range**: Upload date, processing date, plan period
- **Status**: All, Processing, Complete, Error
- **Score Range**: Filter by overall or dimensional scores
- **Organization**: Filter by department or unit
- **Document Type**: Strategic plans, action plans, policies
- **Tags**: Custom categorization tags

**Sort Options:**
- **Upload Date**: Newest/oldest first
- **Processing Date**: Recently processed first
- **Overall Score**: Highest/lowest scoring documents
- **Document Title**: Alphabetical order
- **Organization**: Grouped by department

#### Batch Operations

**Available Actions:**
- **Export Multiple**: Download selected documents and reports
- **Reprocess**: Re-run analysis with updated settings
- **Archive**: Move to archived document section
- **Delete**: Permanently remove documents (admin only)
- **Share**: Generate sharing links for stakeholders
- **Tag Management**: Add/remove tags in bulk

### Individual Document View

#### Document Overview Panel

```
Document: Strategic Plan 2024 - Finance Department
─────────────────────────────────────────────────

Upload Date: January 15, 2024, 10:30 AM
Processed: January 15, 2024, 10:47 AM (17 minutes)
File Size: 2.3 MB (45 pages)
Language: English (auto-detected)
Analyst: Maria Rodriguez

Status: ✅ Complete
Overall Score: 78.5/100

┌─────────────────────────────────────────────────────┐
│                 Dimension Scores                    │
├─────────────────────────────────────────────────────┤
│ Quality Assessment     │ 82/100 │ ████████░░        │
│ Feasibility Analysis   │ 76/100 │ ███████░░░        │
│ Impact Evaluation      │ 85/100 │ █████████░        │
│ Resource Alignment     │ 71/100 │ ███████░░░        │
│                        │        │                  │
│ Decálogo Alignment     │ 74/100 │ ███████░░░        │
└─────────────────────────────────────────────────────┘
```

#### Detailed Analysis Tabs

**Tab 1: Dimension Analysis**
- Interactive charts for each dimension
- Score breakdowns with explanations  
- Comparison with organization averages
- Historical trend analysis (if multiple versions)

**Tab 2: Decálogo Assessment**
- Principle-by-principle evaluation
- Evidence passages for each principle
- Strength and gap analysis
- Recommendations for improvement

**Tab 3: Evidence Traceability**
- Source passages linked to scores
- Document section mapping
- Confidence levels for each assessment
- Manual evidence review and editing

**Tab 4: Report Generation**
- Executive summary generation
- Detailed analysis reports
- Customizable report templates
- PDF export options

## Evidence Traceability

### Understanding Evidence Links

Evidence traceability connects every score and assessment back to specific passages in the source documents. This provides transparency and allows analysts to verify and understand the system's reasoning.

#### Evidence Types

**Direct Evidence:**
- Explicit statements that directly support a score
- Quantitative data and metrics
- Clear policy statements
- Specific implementation details

**Inferential Evidence:**
- Contextual clues that suggest alignment
- Implicit assumptions in the text
- Patterns across multiple sections
- Comparative analysis results

**Circumstantial Evidence:**
- Supporting information that adds context
- Related mentions that provide background
- Cross-references to other documents
- Historical precedent discussions

### Evidence Confidence Levels

**High Confidence (80-100%):**
- Direct, unambiguous statements
- Specific quantitative measures
- Clear policy declarations
- Detailed implementation plans

**Medium Confidence (60-79%):**
- Reasonably clear statements
- Some ambiguity in interpretation
- Indirect references
- Incomplete information

**Low Confidence (Below 60%):**
- Unclear or ambiguous content
- Limited supporting information
- Weak contextual evidence
- Speculative interpretations

### Navigating Evidence Views

#### Evidence Browser Interface

```
Evidence Browser: Quality Assessment - Strategic Objectives
──────────────────────────────────────────────────────────

Confidence: High (87%)        Page: 12        Section: 3.2
Score Contribution: +8.5 points

┌─────────────────────────────────────────────────────────┐
│ Source Text:                                            │
│                                                         │
│ "Our strategic objectives for 2024-2026 include:       │
│ 1. Increase revenue by 15% through digital             │
│    transformation initiatives                           │
│ 2. Reduce operational costs by 8% via process          │
│    optimization                                         │
│ 3. Improve customer satisfaction scores to >90%        │
│ 4. Expand market presence in three new regions"        │
│                                                         │
│ [View Full Context] [Page Image] [Edit Classification] │
└─────────────────────────────────────────────────────────┘

Why this supports Quality Assessment:
• Specific, measurable objectives (15%, 8%, >90%)
• Clear timeline specification (2024-2026)
• Diverse strategic areas covered
• Quantifiable success metrics defined

Related Evidence: [2 more passages] [View All]
```

#### Evidence Management Actions

**Review and Validation:**
- **Accept**: Confirm evidence supports the score
- **Reject**: Remove evidence from score calculation
- **Modify**: Adjust confidence level or contribution weight
- **Annotate**: Add analyst notes and comments

**Cross-Referencing:**
- **Find Similar**: Locate related evidence passages
- **Compare Versions**: View changes across document versions
- **Link External**: Connect to external reference materials
- **Create Themes**: Group related evidence by topics

### Manual Evidence Review Process

#### Step-by-Step Review

1. **Initial Review**
   - Scan all high-confidence evidence
   - Verify evidence supports claimed scores
   - Flag any obvious misclassifications

2. **Detailed Analysis**  
   - Review medium-confidence evidence
   - Check context for ambiguous passages
   - Verify cross-references and connections

3. **Score Validation**
   - Ensure evidence quantity supports score level
   - Check for missing evidence areas
   - Validate score calculations

4. **Documentation**
   - Add analyst notes for future reference
   - Document any manual adjustments
   - Create review summary for stakeholders

#### Quality Assurance Checklist

```
Evidence Review Checklist: Document_ID_12345
──────────────────────────────────────────────

☐ High-confidence evidence reviewed (15 passages)
☐ Score calculations verified
☐ Missing evidence areas identified
☐ Contextual accuracy confirmed
☐ Cross-references validated
☐ Manual adjustments documented
☐ Analyst notes added
☐ Review summary completed

Reviewer: [Analyst Name]
Review Date: [Date]
Review Time: [Duration]
Quality Score: Satisfactory/Needs Improvement
```

### Evidence Reporting

#### Evidence Summary Reports

**Executive Summary:**
- Key evidence highlights
- Score justifications
- Confidence assessments
- Analyst recommendations

**Detailed Evidence Report:**
- Complete evidence catalog
- Source document references
- Confidence level analysis
- Manual review notes

**Stakeholder Briefing:**
- Non-technical explanation
- Visual evidence mapping
- Score interpretation guide
- Next steps recommendations

#### Exporting Evidence

**Export Formats:**
- **PDF Report**: Formatted evidence documentation
- **Excel Spreadsheet**: Tabular evidence data
- **JSON/XML**: Structured data for integration
- **Plain Text**: Simple evidence listings

**Export Options:**
- **All Evidence**: Complete evidence package
- **High Confidence Only**: Most reliable evidence
- **By Dimension**: Evidence grouped by scoring area
- **Custom Selection**: Analyst-selected evidence

## Advanced Features

### Batch Processing

**Use Cases:**
- Annual strategic plan reviews
- Department-wide assessments
- Historical document analysis
- Comparative studies across organizations

**Batch Configuration:**
```
Batch Processing Setup
─────────────────────

Batch Name: Q4_2024_Department_Plans
Documents: 15 selected
Processing Mode: Parallel
Priority: Standard

Analysis Settings:
☑ Full dimensional scoring
☑ Decálogo alignment
☑ Evidence traceability
☐ Cross-document comparison
☑ Automated report generation

Estimated Time: 2 hours 15 minutes
Queue Position: 3rd in line
```

### Comparative Analysis

**Document Comparison:**
- Side-by-side score analysis
- Trend identification across versions
- Benchmark comparisons
- Best practice identification

**Organization-level Insights:**
- Department performance patterns
- Improvement trends over time
- Resource allocation effectiveness
- Strategic alignment assessment

### Integration Capabilities

**Data Export:**
- REST API access to results
- Automated report delivery
- Database integration options
- Business intelligence tools connection

**Notification Systems:**
- Email alerts for completion
- Slack/Teams integration
- Dashboard notifications
- Custom webhook support

## Best Practices for Analysts

### Document Preparation

**Pre-Upload Checklist:**
- Ensure text-based (not scanned) documents
- Verify document completeness
- Check for password protection
- Confirm file naming conventions
- Review metadata requirements

**Quality Optimization:**
- Use clear, descriptive filenames
- Complete all metadata fields
- Add relevant tags for categorization
- Include context in notes section
- Specify analysis priorities

### Analysis Workflow

**Recommended Process:**
1. **Upload and Configure**: Set appropriate analysis settings
2. **Monitor Processing**: Track progress and address any errors
3. **Review Results**: Examine scores and evidence
4. **Validate Evidence**: Verify key evidence passages
5. **Generate Reports**: Create appropriate outputs
6. **Share Insights**: Distribute findings to stakeholders

**Time Management:**
- Batch similar documents together
- Use off-peak hours for large uploads  
- Prioritize urgent documents
- Schedule regular review sessions
- Maintain processing logs

### Quality Assurance

**Regular Validation:**
- Spot-check evidence accuracy weekly
- Compare system scores with manual assessments
- Review and update analysis templates
- Maintain feedback logs for improvements
- Train new team members on validation processes

**Continuous Improvement:**
- Track score accuracy over time
- Identify common evidence misclassifications
- Request system updates based on needs
- Share best practices with team
- Document lessons learned

### Collaboration and Communication

**Stakeholder Engagement:**
- Share appropriate level of detail
- Explain scoring methodology clearly
- Provide actionable recommendations
- Schedule regular review meetings
- Maintain audit trails

**Team Coordination:**
- Assign document ownership clearly
- Use consistent tagging practices
- Share analysis templates
- Coordinate batch processing schedules
- Maintain shared documentation

### Troubleshooting and Support

**Common Issues Resolution:**
- Maintain troubleshooting log
- Know escalation procedures
- Document workarounds
- Share solutions with team
- Request training updates

**Getting Help:**
- Technical Support: support@nlpengine.example.com
- User Community: forum.nlpengine.example.com
- Documentation: docs.nlpengine.example.com
- Training Resources: training.nlpengine.example.com
- Video Tutorials: Available in Help menu

---

*This manual is updated regularly. Check the system's Help section for the latest version and release notes.*