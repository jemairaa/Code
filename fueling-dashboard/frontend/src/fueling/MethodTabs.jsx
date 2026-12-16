import { methods } from './reference';

export default function MethodTabs({ results, selected, onSelect }) {
  return (
    <div className="method-tabs">
      {methods.map((method) => {
        const result = results[method.key];
        return (
          <button
            key={method.key}
            type="button"
            className={`method-tab${method.key === selected ? ' active' : ''}`}
            onClick={() => onSelect(method.key)}
          >
            {method.name}
            <small>
              {result.has_equipment ? (
                <>
                  <span className={`tab-status ${result.yes ? 'yes' : 'no'}`}>{result.yes ? 'Yes' : 'No'}</span>{' '}
                  {result.fueled_count} of {result.total_loads}
                </>
              ) : (
                <span className="tab-status">Not available</span>
              )}
            </small>
          </button>
        );
      })}
    </div>
  );
}
