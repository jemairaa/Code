import { DAY, formatClock, minutesText } from './format';

const icons = { bad: '⚠', ok: '✓', info: '•' };

function CheckList({ limits }) {
  return (
    <ul className="limits">
      {limits.map((limit) => (
        <li key={limit.name} className={limit.status}>
          <span className="limit-icon">{icons[limit.status]}</span>
          <span>
            <strong>{limit.name}</strong> {limit.text}
          </span>
        </li>
      ))}
    </ul>
  );
}

export default function AnswerBox({ result }) {
  if (result.total_loads === 0) return <div className="answer">No loads have been entered.</div>;

  const problems = result.limits.filter((limit) => limit.status === 'bad');
  const others = result.limits.filter((limit) => limit.status !== 'bad');
  const short = result.total_loads - result.fueled_count;

  return (
    <div className={`answer ${result.yes ? 'yes' : 'no'}`}>
      <div className="answer-top">
        <span className="answer-word">{result.yes ? 'Yes' : 'No'}</span>
        <span className="answer-text">
          <strong>
            {result.fueled_count} of {result.total_loads} loads fueled within 24 hours
            {short > 0 && ` · ${short} not fueled`}
          </strong>
          {result.yes && (
            <span className="answer-done">
              The last load is completed at {formatClock(result.last_done)}, with {minutesText(DAY - result.last_done)}{' '}
              remaining.
            </span>
          )}
        </span>
      </div>
      {problems.length > 0 && <CheckList limits={problems} />}
      {others.length > 0 && (
        <details className="all-checks">
          <summary>Show all checks ({others.length} more)</summary>
          <CheckList limits={others} />
        </details>
      )}
    </div>
  );
}
