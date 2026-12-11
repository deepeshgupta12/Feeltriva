import { useEffect, useState, type ReactNode } from 'react';

import type { AssessmentService } from '@/api/assessmentService';
import { SampleContext } from '@/state/sample';
import { useServices } from '@/state/services';

// Asked once per visit and service; the answer does not change while the service runs.
const asked = new WeakMap<AssessmentService, Promise<boolean>>();

/**
 * Tells the screens of a check whether what they show is sample content (M5.8d): always in the design demo; in live
 * mode as the service says. It is rendered inside `SessionGate`, so the service is asked only by a caller whose
 * session it has returned. Until it has said, or when it cannot be asked, content is taken to be sample.
 */
export function SampleProvider({ children }: { children: ReactNode }) {
  const { mock, assessment } = useServices();
  const [served, setServed] = useState<boolean | null>(null);
  useEffect(() => {
    if (mock) return;
    let current = true;
    let answer = asked.get(assessment);
    if (!answer) {
      answer = assessment.getRelease().then((release) => release.sample);
      asked.set(assessment, answer);
    }
    answer.then(
      (sample) => {
        if (current) setServed(sample);
      },
      () => {
        asked.delete(assessment); // asked again next time; meanwhile it stays labelled sample
      },
    );
    return () => {
      current = false;
    };
  }, [mock, assessment]);
  return <SampleContext.Provider value={mock !== null || served !== false}>{children}</SampleContext.Provider>;
}
