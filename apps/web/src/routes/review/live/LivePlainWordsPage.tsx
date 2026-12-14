import { useId, useState, type FormEvent } from 'react';

import { field, ReviewApiError, type LiveReviewApi, type ReviewItem } from '@/api/liveReview';
import { Button } from '@/components/ui/Button';

import { LiveListPage, type ListScreen } from './LiveListPage';
import { whoWrote } from './words';

/** E2E1c2 (E165): a reviewer changes the everyday words of a symptom, and says why. */
function PlainWordsForm({ api, item, onSaved }: { api: LiveReviewApi; item: ReviewItem; onSaved: () => void }) {
  const id = useId();
  const [name, setName] = useState(field(item, 'everyday_name'));
  const [question, setQuestion] = useState(field(item, 'question'));
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await api.post(`/plain-words/${encodeURIComponent(field(item, 'feature_id'))}`, {
        name: name.trim(),
        question: question.trim(),
        note: note.trim(),
      });
      setMessage('Saved. People see it once the serving bundle is written again.');
      onSaved();
    } catch (caught) {
      setError(caught instanceof ReviewApiError ? caught.message : 'This could not be recorded.');
    } finally {
      setBusy(false);
    }
  };

  const fields: ReadonlyArray<readonly [string, string, string, (value: string) => void]> = [
    ['name', 'Everyday name', name, setName],
    ['question', 'Question a person is asked', question, setQuestion],
    ['note', 'Why you change them', note, setNote],
  ];
  return (
    <form onSubmit={(event) => void save(event)} noValidate className="space-y-2">
      <p className="font-display text-base font-bold text-ink">Change the everyday words</p>
      <p className="text-ink-secondary">
        Words anyone understands, meaning exactly this symptom. The name is short and is not a question; the question is
        one question ending with a question mark.
      </p>
      {fields.map(([key, label, value, set]) => (
        <div key={key}>
          <label htmlFor={`${id}-${key}`} className="mb-1 block text-sm font-medium text-ink-secondary">
            {label}
          </label>
          <input
            id={`${id}-${key}`}
            type="text"
            value={value}
            maxLength={key === 'note' ? 4000 : 400}
            onChange={(event) => set(event.target.value)}
            className="field-control"
          />
        </div>
      ))}
      {error ? (
        <p role="alert" className="text-sm font-medium text-urgent">
          {error}
        </p>
      ) : null}
      <Button type="submit" size="sm" variant="secondary" loading={busy} loadingLabel="Saving…">
        Save the everyday words
      </Button>
      <p role="status" className="min-h-6 font-medium text-info">
        {message}
      </p>
    </form>
  );
}

const PLAIN_WORDS: ListScreen = {
  title: 'Everyday words for symptoms',
  intro: (
    <>
      <p>
        What a person sees in place of a symptom’s stored name, and the question they are asked about it. Claude wrote
        them; each was kept only when it named nothing the stored names do not and, read back as a person’s message,
        meant the same symptom. Where there are none, people see the stored name.
      </p>
      <p>
        You can change any of them: open the row and say why. A change is shown to people once the serving bundle is
        written again.
      </p>
    </>
  ),
  path: '/plain-words',
  targetType: 'feature',
  idField: 'feature_id',
  caption: 'Symptoms and their everyday words',
  searchLabel: 'Search the stored or everyday names',
  titleOf: (item) => field(item, 'stored_name'),
  columns: [
    { heading: 'Stored name', cell: (item) => field(item, 'stored_name') },
    { heading: 'Everyday name', cell: (item) => field(item, 'everyday_name') || 'None yet' },
    { heading: 'Question a person is asked', cell: (item) => field(item, 'question') || 'None yet' },
    { heading: 'Written by', cell: (item) => whoWrote(field(item, 'written_by')) },
  ],
  details: (item) => [
    { label: 'Stored name', value: field(item, 'stored_name') },
    { label: 'Everyday name', value: field(item, 'everyday_name') || 'None yet' },
    { label: 'Question a person is asked', value: field(item, 'question') || 'None yet' },
    { label: 'Written by', value: whoWrote(field(item, 'written_by')) },
    { label: 'Why it was changed', value: field(item, 'note') || 'Not changed by a reviewer' },
  ],
  notesOnly: () =>
    'The everyday words take no decision: change them below. A note written here stays with the symptom.',
  extra: (item, { api, reload }) => <PlainWordsForm api={api} item={item} onSaved={reload} />,
};

export const LivePlainWordsPage = () => <LiveListPage screen={PLAIN_WORDS} />;
