import OpenAI from 'openai';
import { RequestPayload, Response, ResponseSchema } from './types.js';

const DEFAULT_MODEL = process.env.OPENAI_MODEL || 'gpt-4o-mini';

export async function planApplication(payload: RequestPayload): Promise<Response> {
  const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });
  if (!client.apiKey) {
    throw new Error('OPENAI_API_KEY not set');
  }

  const system = `You map job application form fields to applicant data and return strict JSON. Only map when highly confident. Prefer selectors with id/name. Include a confidence score per mapping. If a cover letter field exists, return a short tailored letter. Keep outputs under 20k chars.

Return JSON matching this exact schema:
{
  "mappings": [{"selector": "string", "targetField": "firstName|lastName|email|phone|location|linkedin|website|resumeUpload|coverLetter", "confidence": 0.0}],
  "transforms": {"phone": {"value": "string", "reason": "string", "applied": true}},
  "coverLetter": {"present": true, "text": "string"},
  "unmatched": [{"selector": "string", "reason": "string"}],
  "meta": {"atsGuess": "Greenhouse|Lever|Workday|unknown", "notes": "string"}
}`;

  const user = {
    role: 'user' as const,
    content: JSON.stringify(payload, null, 2)
  };

  const response = await client.chat.completions.create({
    model: DEFAULT_MODEL,
    temperature: 0.1,
    response_format: { type: 'json_object' },
    messages: [
      { role: 'system', content: system },
      user,
    ],
  });

  const raw = response.choices?.[0]?.message?.content || '{}';
  let parsed: any;
  
  try {
    parsed = JSON.parse(raw);
  } catch (e) {
    console.warn('Failed to parse OpenAI response, using defaults');
    parsed = {};
  }

  // Defensive defaults
  if (!parsed || typeof parsed !== 'object') parsed = {};
  if (!Array.isArray(parsed.mappings)) parsed.mappings = [];
  if (!Array.isArray(parsed.unmatched)) parsed.unmatched = [];
  if (!parsed.meta) parsed.meta = {};

  return ResponseSchema.parse(parsed);
}