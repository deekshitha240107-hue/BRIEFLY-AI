import { jsPDF } from 'jspdf'

export function buildBriefMarkdown(brief) {
  if (brief.refined_brief_markdown) {
    return brief.refined_brief_markdown
  }

  const listSection = (title, items, fallback = '_None specified yet._') => {
    const body =
      items && items.length > 0
        ? items.map((item) => `- ${item}`).join('\n')
        : fallback
    return `## ${title}\n${body}`
  }

  return [
    `# ${brief.project_title}`,
    `> **${brief.status_label || 'DRAFT — Pending Human Approval'}**`,
    `> Clarity Score: ${brief.clarity_score_before ?? 0}/100 → ${brief.clarity_score_after ?? 0}/100`,
    `> Generated: ${brief.generated_at || new Date().toISOString()}`,
    '',
    '## 1. Executive Overview',
    brief.executive_overview || '',
    '',
    listSection('2. Objectives', brief.objectives),
    '',
    listSection('3. Target Users & Roles', brief.target_users),
    '',
    listSection('4. In-Scope Deliverables', brief.in_scope),
    '',
    listSection('5. Out of Scope / Deferred', brief.out_of_scope, '_No exclusions recorded yet._'),
    '',
    listSection('6. Confirmed Functional Requirements', brief.confirmed_functional_requirements),
    '',
    listSection('7. Non-Functional Considerations', brief.non_functional_considerations),
    '',
    listSection('8. Constraints', brief.constraints),
    '',
    listSection(
      '9. Assumptions Requiring Approval',
      brief.assumptions_requiring_approval,
      '_No unapproved assumptions remaining._'
    ),
    '',
    listSection(
      '10. Unresolved Questions & Open Items',
      brief.unresolved_questions,
      '_All clarification questions addressed._'
    ),
    '',
    listSection(
      '11. Suggested Technology Direction (AI Suggestion — Not Confirmed)',
      brief.suggested_tech_direction
    ),
    '',
    listSection('12. Expected Outcomes & Success Criteria', brief.expected_outcomes),
  ].join('\n')
}

export function downloadBriefMarkdown(brief) {
  const markdown = buildBriefMarkdown(brief)
  const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  const slug = (brief.project_title || 'BRIEFLY-AI-Project-Brief')
    .replace(/[^a-zA-Z0-9-_]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60)
  link.href = url
  link.download = `${slug || 'BRIEFLY-AI-Project-Brief'}.md`
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export function exportBriefClientPdf(brief) {
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' })
  const pageWidth = doc.internal.pageSize.getWidth()
  const pageHeight = doc.internal.pageSize.getHeight()
  const margin = 18
  const maxWidth = pageWidth - margin * 2
  let y = margin

  const ensureSpace = (needed = 10) => {
    if (y + needed > pageHeight - 18) {
      doc.addPage()
      y = margin
    }
  }

  const addSectionHeading = (title) => {
    ensureSpace(14)
    y += 4
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(12)
    doc.setTextColor(11, 22, 61)
    doc.text(title, margin, y)
    y += 1.5
    doc.setDrawColor(203, 213, 225)
    doc.setLineWidth(0.3)
    doc.line(margin, y, pageWidth - margin, y)
    y += 5
  }

  const addParagraph = (text, color = [30, 41, 59], size = 9.5, italic = false) => {
    doc.setFont('helvetica', italic ? 'italic' : 'normal')
    doc.setFontSize(size)
    doc.setTextColor(...color)
    const lines = doc.splitTextToSize(text || '', maxWidth)
    for (const line of lines) {
      ensureSpace(6)
      doc.text(line, margin, y)
      y += 4.8
    }
    y += 2
  }

  const addBulletList = (items, emptyText = 'None specified yet.') => {
    if (!items || items.length === 0) {
      addParagraph(emptyText, [100, 116, 139], 9, true)
      return
    }
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(9.5)
    doc.setTextColor(30, 41, 59)
    for (const item of items) {
      const lines = doc.splitTextToSize(item, maxWidth - 5)
      ensureSpace(lines.length * 4.8 + 2)
      doc.setTextColor(29, 78, 216)
      doc.text('•', margin + 1, y)
      doc.setTextColor(30, 41, 59)
      for (let i = 0; i < lines.length; i += 1) {
        doc.text(lines[i], margin + 5, y)
        y += 4.8
      }
      y += 1
    }
    y += 1.5
  }

  // Eyebrow
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(8.5)
  doc.setTextColor(29, 78, 216)
  doc.text('BRIEFLY AI  |  TEAM CLARITYX  |  PROJECT BRIEF', margin, y)
  y += 7

  // Title
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(18)
  doc.setTextColor(11, 22, 61)
  const titleLines = doc.splitTextToSize(brief.project_title || 'Project Brief', maxWidth)
  for (const line of titleLines) {
    doc.text(line, margin, y)
    y += 7.5
  }

  // Draft status box
  doc.setFillColor(254, 243, 199)
  doc.setDrawColor(252, 211, 77)
  doc.roundedRect(margin, y, maxWidth, 9, 1.5, 1.5, 'FD')
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(8.5)
  doc.setTextColor(146, 64, 14)
  doc.text(
    `${brief.status_label || 'DRAFT — Pending Human Approval'}   •   Clarity Score: ${brief.clarity_score_before ?? 0}/100 -> ${brief.clarity_score_after ?? 0}/100`,
    margin + 3,
    y + 5.8
  )
  y += 13

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.5)
  doc.setTextColor(100, 116, 139)
  doc.text(`Generated: ${brief.generated_at || new Date().toLocaleString()}`, margin, y)
  y += 4

  addSectionHeading('1. Executive Overview')
  addParagraph(brief.executive_overview)

  addSectionHeading('2. Objectives')
  addBulletList(brief.objectives)

  addSectionHeading('3. Target Users & Roles')
  addBulletList(brief.target_users)

  addSectionHeading('4. In-Scope Deliverables')
  addBulletList(brief.in_scope)

  addSectionHeading('5. Out of Scope / Deferred')
  addBulletList(brief.out_of_scope, 'No exclusions recorded yet.')

  addSectionHeading('6. Confirmed Functional Requirements')
  addBulletList(brief.confirmed_functional_requirements)

  addSectionHeading('7. Non-Functional Considerations')
  addBulletList(brief.non_functional_considerations)

  addSectionHeading('8. Constraints')
  addBulletList(brief.constraints)

  addSectionHeading('9. Assumptions Requiring Approval')
  addBulletList(brief.assumptions_requiring_approval, 'No unapproved assumptions remaining.')

  addSectionHeading('10. Unresolved Questions & Open Items')
  addBulletList(brief.unresolved_questions, 'All clarification questions addressed.')

  addSectionHeading('11. Suggested Technology Direction (AI Suggestion — Not Confirmed)')
  addBulletList(brief.suggested_tech_direction)

  addSectionHeading('12. Expected Outcomes & Success Criteria')
  addBulletList(brief.expected_outcomes)

  if (brief.decision_history && brief.decision_history.length > 0) {
    addSectionHeading('13. Review & Decision History')
    addBulletList(
      brief.decision_history.slice(0, 20).map(
        (d) => `[${d.action}] ${d.item}${d.note ? ` — ${d.note}` : ''}`
      )
    )
  }

  // Footers with page numbers
  const totalPages = doc.getNumberOfPages()
  for (let p = 1; p <= totalPages; p += 1) {
    doc.setPage(p)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(8)
    doc.setTextColor(100, 116, 139)
    doc.text('Briefly AI (Team ClarityX) — Draft pending human review', margin, pageHeight - 9)
    doc.text(`Page ${p} of ${totalPages}`, pageWidth - margin, pageHeight - 9, {
      align: 'right',
    })
  }

  const slug = (brief.project_title || 'BRIEFLY-AI-Project-Brief')
    .replace(/[^a-zA-Z0-9-_]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60)
  doc.save(`${slug || 'BRIEFLY-AI-Project-Brief'}.pdf`)
}
