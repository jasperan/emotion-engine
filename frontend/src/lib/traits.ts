export type TraitKey =
	| 'openness'
	| 'conscientiousness'
	| 'extraversion'
	| 'agreeableness'
	| 'neuroticism'
	| 'risk_tolerance'
	| 'empathy_level'
	| 'leadership';

/** The personality scores that shape how a person acts, each from 1 (`low`) to 10 (`high`). */
export const TRAITS: { key: TraitKey; name: string; low: string; high: string }[] = [
	{ key: 'openness', name: 'Openness', low: 'Conventional', high: 'Curious' },
	{ key: 'conscientiousness', name: 'Conscientiousness', low: 'Spontaneous', high: 'Organised' },
	{ key: 'extraversion', name: 'Extraversion', low: 'Reserved', high: 'Outgoing' },
	{ key: 'agreeableness', name: 'Agreeableness', low: 'Sceptical', high: 'Cooperative' },
	{ key: 'neuroticism', name: 'Neuroticism', low: 'Steady', high: 'Anxious' },
	{ key: 'risk_tolerance', name: 'Risk tolerance', low: 'Careful', high: 'Takes risks' },
	{ key: 'empathy_level', name: 'Empathy', low: 'Detached', high: 'Empathetic' },
	{ key: 'leadership', name: 'Leadership', low: 'Follows', high: 'Takes charge' }
];
