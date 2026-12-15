import { useId, useState, type FormEvent } from 'react';

import { field, ReviewApiError, type LiveReviewApi, type ReviewItem } from '@/api/liveReview';
import { Button } from '@/components/ui/Button';

import { LiveListPage, type ListScreen } from './LiveListPage';

interface Answer {
  answer: string;
  source: string;
  words: string | null;
}

const answersOf = (item: ReviewItem): Answer[] => (Array.isArray(item.answers) ? (item.answers as Answer[]) : []);

/** How a person answers the question, in plain words. */
function howAnswered(item: ReviewItem): string {
  const kind = field(item, 'answer_kind');
  if (kind === 'number') {
    return 'A number from 0 to 10';
  }
  if (kind === 'place') {
    return `In their own words; ${answersOf(item).length} places of the body to match`;
  }
  return `${answersOf(item).length} answers to choose from`;
}

/** Only the places were read back (E2E1f2a): the questions and answers were checked by rules. */
const whoWroteIt = (writtenBy: string): string =>
  writtenBy.startsWith('anthropic:') ? 'Claude (a language model), checked by rules' : `Changed by ${writtenBy}`;

/** E2E1f2b (E168): a reviewer changes the question, or one of its answers, and says why. */
function ChoiceWordsForm({ api, item, onSaved }: { api: LiveReviewApi; item: ReviewItem; onSaved: () => void }) {
  const id = useId();
  const answers = answersOf(item);
  const [question, setQuestion] = useState(field(item, 'question'));
  const [answer, setAnswer] = useState('');
  const [words, setWords] = useState('');
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const choose = (code: string) => {
    setAnswer(code);
    setWords(answers.find((a) => a.answer === code)?.words ?? '');
  };

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await api.post(`/choice-words/${encodeURIComponent(field(item, 'feature_id'))}`, {
        question: question.trim(),
        answers: answer ? { [answer]: words.trim() } : {},
        note: note.trim(),
      });
      setMessage('Saved. People are asked in these words once the app asks these questions.');
      onSaved();
    } catch (caught) {
      setError(caught instanceof ReviewApiError ? caught.message : 'This could not be recorded.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={(event) => void save(event)} noValidate className="space-y-2">
      <p className="font-display text-base font-bold text-ink">Change the wording</p>
      <p className="text-ink-secondary">
        Words anyone understands, asking exactly what the source asks. The question is one question ending with a
        question mark; an answer is at most six words.
      </p>
      <div>
        <label htmlFor={`${id}-question`} className="mb-1 block text-sm font-medium text-ink-secondary">
          Question a person is asked
        </label>
        <input
          id={`${id}-question`}
          type="text"
          value={question}
          maxLength={400}
          onChange={(event) => setQuestion(event.target.value)}
          className="field-control"
        />
      </div>
      {answers.length ? (
        <>
          <div>
            <label htmlFor={`${id}-answer`} className="mb-1 block text-sm font-medium text-ink-secondary">
              Answer to change
            </label>
            <select
              id={`${id}-answer`}
              value={answer}
              onChange={(event) => choose(event.target.value)}
              className="field-control"
            >
              <option value="">None: change only the question</option>
              {answers.map((a) => (
                <option key={a.answer} value={a.answer}>
                  {a.source || a.answer}
                  {a.words ? ` (now “${a.words}”)` : ''}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor={`${id}-words`} className="mb-1 block text-sm font-medium text-ink-secondary">
              Its words
            </label>
            <input
              id={`${id}-words`}
              type="text"
              value={words}
              maxLength={200}
              disabled={!answer}
              onChange={(event) => setWords(event.target.value)}
              className="field-control"
            />
          </div>
        </>
      ) : null}
      <div>
        <label htmlFor={`${id}-note`} className="mb-1 block text-sm font-medium text-ink-secondary">
          Why you change them
        </label>
        <input
          id={`${id}-note`}
          type="text"
          value={note}
          maxLength={4000}
          onChange={(event) => setNote(event.target.value)}
          className="field-control"
        />
      </div>
      {error ? (
        <p role="alert" className="text-sm font-medium text-urgent">
          {error}
        </p>
      ) : null}
      <Button type="submit" size="sm" variant="secondary" loading={busy} loadingLabel="Saving…">
        Save the wording
      </Button>
      <p role="status" className="min-h-6 font-medium text-info">
        {message}
      </p>
    </form>
  );
}

const CHOICE_WORDS: ListScreen = {
  title: 'Questions with answers to choose from',
  intro: (
    <>
      <p>
        Questions a data source asked with several possible answers, such as what a pain feels like or how strong it is,
        and the words a person will be asked them in. Claude wrote the words from the source’s English and its original
        French, and they were kept only when they passed checks by rules. The words for places of the body were also
        read back: each had to point to its own place.
      </p>
      <p>
        You can change a question or any of its answers: open the row and say why. People are asked in these words once
        the app asks these questions.
      </p>
    </>
  ),
  path: '/choice-words',
  targetType: 'feature',
  idField: 'feature_id',
  caption: 'Questions with several answers and their wording',
  searchLabel: 'Search the source’s question or the wording',
  titleOf: (item) => field(item, 'source_question') || field(item, 'stored_name'),
  columns: [
    { heading: 'Question the source asked', cell: (item) => field(item, 'source_question') },
    { heading: 'Question a person is asked', cell: (item) => field(item, 'question') },
    { heading: 'How it is answered', cell: howAnswered },
    { heading: 'Written by', cell: (item) => whoWroteIt(field(item, 'written_by')) },
  ],
  details: (item) => [
    { label: 'Question the source asked', value: field(item, 'source_question') },
    { label: 'Question a person is asked', value: field(item, 'question') },
    { label: 'How it is answered', value: howAnswered(item) },
    ...answersOf(item).map((a) => ({ label: a.source || a.answer, value: a.words ?? 'The source’s own words' })),
    { label: 'Written by', value: whoWroteIt(field(item, 'written_by')) },
    { label: 'Why it was changed', value: field(item, 'note') || 'Not changed by a reviewer' },
  ],
  notesOnly: () => 'The wording takes no decision: change it below. A note written here stays with the question.',
  extra: (item, { api, reload }) => <ChoiceWordsForm api={api} item={item} onSaved={reload} />,
};

export const LiveChoiceWordsPage = () => <LiveListPage screen={CHOICE_WORDS} />;
