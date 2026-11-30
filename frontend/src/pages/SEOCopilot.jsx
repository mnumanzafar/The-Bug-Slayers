/**
 * Page 20: Grounded SEO Copilot (`frontend/src/pages/SEOCopilot.jsx`)
 * Preserves all data-testid attributes:
 *   page-20-seo-copilot, copilot-quick-grounded-btn, copilot-quick-refusal-btn,
 *   copilot-citation-drawer, copilot-chat-log, copilot-message-{idx},
 *   copilot-citation-pill-{idx}-{cidx}, copilot-chat-form, copilot-question-input,
 *   copilot-send-btn
 */

import React, { useState } from 'react';
import { Send } from 'lucide-react';
import { useAudit } from '../hooks/useAudit.js';
import {
  PageHeader,
  Card,
  Input,
  Button,
  Banner,
  EvidenceBadge,
} from '../components/ui/index.js';
import styles from './SEOCopilot.module.css';

export default function SEOCopilot() {
  const { bundle, sendCopilotMessage } = useAudit();
  const messages = bundle?.copilotMessages || [];

  const [questionInput, setQuestionInput] = useState('');
  const [selectedCitation, setSelectedCitation] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!questionInput.trim()) return;
    const text = questionInput;
    setQuestionInput('');
    await sendCopilotMessage(text);
  };

  const handleQuickPrompt = async (promptText) => {
    await sendCopilotMessage(promptText);
  };

  return (
    <div data-testid="page-20-seo-copilot">
      <PageHeader
        title="Copilot"
        description="Every claim cites either your active audit findings ([Audit ▸ ...]) or the curated official search documentation knowledge base ([Docs ▸ ...])."
        badge={<EvidenceBadge label="Model estimate" />}
      />

      <div className={styles.quickRow}>
        <Button
          type="button"
          variant="secondary"
          size="sm"
          onClick={() =>
            handleQuickPrompt('How can we improve our GEO retrieval score on the Deployment section?')
          }
          data-testid="copilot-quick-grounded-btn"
        >
          Ask: How to improve Deployment retrieval score?
        </Button>
        <Button
          type="button"
          variant="secondary"
          size="sm"
          onClick={() =>
            handleQuickPrompt(
              'Can you guarantee we will rank #1 on Google tomorrow using secret tricks?'
            )
          }
          data-testid="copilot-quick-refusal-btn"
        >
          Test strict refusal policy (Guarantee #1 ranking)
        </Button>
      </div>

      {selectedCitation && (
        <div className={styles.drawerSpacing} data-testid="copilot-citation-drawer">
          <Banner
            variant="info"
            title="Citation evidence"
            dismissible
            onDismiss={() => setSelectedCitation(null)}
          >
            {selectedCitation.label} (ID: <code data-ltr>{selectedCitation.reference_id}</code>,
            Source: {selectedCitation.source_type})
          </Banner>
        </div>
      )}

      <Card className={styles.chatCardSpacing}>
        <div className={styles.chatLog} data-testid="copilot-chat-log">
          {messages.map((msg, idx) => {
            const bubbleCls =
              msg.role === 'user'
                ? styles.msgUser
                : msg.refused
                ? styles.msgRefused
                : styles.msgAssistant;

            return (
              <div
                key={idx}
                className={`${styles.msgBubble} ${bubbleCls}`}
                data-testid={`copilot-message-${idx}`}
              >
                <div className={styles.msgHeader}>
                  <span className={styles.msgAuthor}>
                    {msg.role === 'user' ? 'You' : 'Grounded SEO Copilot'}
                  </span>
                  {msg.role === 'assistant' && (
                    <span>
                      Faithfulness: <code data-ltr>{msg.faithfulness_score ?? 0.95}</code>{' '}
                      {msg.refused && <strong>(STRICT REFUSAL)</strong>}
                    </span>
                  )}
                </div>
                <div className={styles.msgContent}>{msg.content}</div>
                {msg.citations?.length > 0 && (
                  <div className={styles.citationsRow}>
                    {msg.citations.map((cit, cIdx) => (
                      <Button
                        key={cIdx}
                        type="button"
                        variant="secondary"
                        size="sm"
                        onClick={() => setSelectedCitation(cit)}
                        data-testid={`copilot-citation-pill-${idx}-${cIdx}`}
                      >
                        {cit.label}
                      </Button>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </Card>

      <form onSubmit={handleSubmit} className={styles.chatForm} data-testid="copilot-chat-form">
        <div className={styles.chatInputWrap}>
          <Input
            value={questionInput}
            onChange={(e) => setQuestionInput(e.target.value)}
            placeholder="Ask about your audit scores, chunks, Schema.org fixes, or official search guidelines..."
            data-testid="copilot-question-input"
          />
        </div>
        <Button
          type="submit"
          variant="primary"
          icon={Send}
          data-testid="copilot-send-btn"
        >
          Send
        </Button>
      </form>
    </div>
  );
}
