import { Volume2 } from 'lucide-react';
import type { PhraseGroup } from '../types';

interface MarcoCodeSectionProps {
  phrases: PhraseGroup[];
  onPlayPhrase: (phrase: PhraseGroup) => void;
}

interface ValueItem {
  title: string;
  description: string;
  phraseIds: string[];
}

const MARCO_VALUES: ValueItem[] = [
  {
    title: 'Generosity over meanness',
    description:
      'Feed people properly, never tease them on the plate. One thing Marco hates in the world of gastronomy is meanness.',
    phraseIds: ['dont-be-mean', 'gem-because-they-were-generous'],
  },
  {
    title: 'Simplicity above ego',
    description:
      'No technical fireworks required. Strip away the arrogance and focus on method, flavour, and a little bit of understanding.',
    phraseIds: ['its-as-simple-as-that', 'its-simple', 'little-bit-of-understanding'],
  },
  {
    title: 'Mother Nature is the true artist',
    description:
      'The cook is only the architect. Respect the natural shape and sweetness of the ingredient instead of turning it into something it is not.',
    phraseIds: ['mother-nature', 'gem-the-truth-is-i-m-just-the-architect'],
  },
  {
    title: 'Perfection is little things done well',
    description:
      'From grating an onion to remove acidity to peeling a stalk of celery cleanly. Invest the time in the basics.',
    phraseIds: ['perfection-little-things', 'removing-water-acidity', 'method-creates-flavor'],
  },
  {
    title: 'The choice is always yours',
    description:
      'Return three Michelin stars at thirty-seven. Drop a Knorr stock pot in the pan. Ignore the critics and cook for the eating.',
    phraseIds: ['its-your-choice', 'think-about-it', 'its-about-the-eating'],
  },
  {
    title: 'Touch every dish with your eyes',
    description:
      'Think about the job in hand, use every sense, and finish with quiet authority. There we are. And there we have it.',
    phraseIds: ['think-about-the-job-at-hand', 'and-there-we-have-it', 'there-we-are'],
  },
];

export function MarcoCodeSection({ phrases, onPlayPhrase }: MarcoCodeSectionProps) {
  const byId = new Map(phrases.map((p) => [p.id, p]));

  return (
    <section className="marco-code" aria-labelledby="marco-code-heading">
      <div className="marco-code-header">
        <h2 id="marco-code-heading" className="marco-code-title">
          The Marco Code
        </h2>
        <p className="marco-code-note">
          Six principles distilled straight from the kitchen. Select any principle to hear Marco deliver it.
        </p>
      </div>

      <div className="values-menu">
        {MARCO_VALUES.map((item) => {
          const matched = item.phraseIds.map((id) => byId.get(id)).find(Boolean);
          return (
            <button
              key={item.title}
              type="button"
              className="value-row"
              onClick={() => {
                if (matched) onPlayPhrase(matched);
              }}
              disabled={!matched}
            >
              <h3 className="value-title">{item.title}</h3>
              <p className="value-desc">{item.description}</p>
              {matched && (
                <span className="value-play-hint">
                  <Volume2 size={14} /> Hear “{matched.label}”
                </span>
              )}
            </button>
          );
        })}
      </div>
    </section>
  );
}
