type SectionHeadingProps = { eyebrow?: string; title: string; action?: string; onAction?: () => void }

export function SectionHeading({ eyebrow, title, action, onAction }: SectionHeadingProps) {
  return <div className="section-heading"> <div>{eyebrow && <span className="eyebrow">{eyebrow}</span>}<h2>{title}</h2></div>{action && <button className="text-button" onClick={onAction}>{action}</button>}</div>
}

