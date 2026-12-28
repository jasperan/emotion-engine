// What a new run is started with, and what it will cost in model calls.
import { count } from './format.ts';

/** The built-in scenarios allow 100 steps, which is hours on a local model. */
export const USUAL_STEPS = 8;

/** The usual length, or the scenario's own limit if that is shorter. */
export function suggestedSteps(limit: number | null | undefined): number {
	return Math.min(limit && limit > 0 ? limit : USUAL_STEPS, USUAL_STEPS);
}

/**
 * A grounded person takes one model call per step and the environment one. In the older mode a
 * person takes up to three (think, plan, act), and not everybody gets a turn.
 */
export function modelCalls(people: number, steps: number | null, grounded: boolean): string {
	if (!steps || !Number.isInteger(steps) || steps < 1) return '';
	return grounded
		? `About ${count(people * steps + steps, 'model call')}`
		: `Up to about ${count(3 * people * steps + steps, 'model call')}`;
}
