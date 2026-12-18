import { Atom, Code2, Globe, BrainCircuit, Users } from 'lucide-react';

export const DOMAIN_META = {
  'Science & Technology': { icon: Atom, tone: 'ok', blurb: 'AI, internet, cloud, energy and emerging tech' },
  'Python Programming': { icon: Code2, tone: 'warn', blurb: 'Core language, data structures, async, internals' },
  'Web Development': { icon: Globe, tone: 'brand', blurb: 'HTML/CSS, HTTP, Flask, APIs, security, performance' },
  'Data Science & AI': { icon: BrainCircuit, tone: 'good', blurb: 'ML concepts, metrics, models and data handling' },
  'HR & Behavioral': { icon: Users, tone: 'bad', blurb: 'Teamwork, leadership, conflict and career goals' },
};

export const DIFFICULTY_META = {
  Easy: { tone: 'good', blurb: 'Fundamentals and definitions' },
  Medium: { tone: 'warn', blurb: 'Applied understanding' },
  Hard: { tone: 'bad', blurb: 'In-depth and scenario based' },
};

export const domainMeta = (c) => DOMAIN_META[c] || { icon: Atom, tone: 'brand', blurb: '' };
