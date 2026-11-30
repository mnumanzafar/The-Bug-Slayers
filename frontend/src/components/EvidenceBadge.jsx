/**
 * Evidence-Type Badge Component (`frontend/src/components/EvidenceBadge.jsx`)
 * Re-exports the redesigned token-based EvidenceBadge primitive (`src/components/ui/EvidenceBadge.jsx`)
 * so all pages importing `../components/EvidenceBadge.jsx` get the new icon + soft-chip design
 * while preserving `data-testid="evidence-badge"`.
 */

export { default } from './ui/EvidenceBadge.jsx';
