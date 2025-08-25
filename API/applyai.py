#!/usr/bin/env python3
"""
Apply.ai - Clean 4-Phase Pipeline
Agentic job application filler with structured LLM planning and Playwright execution.
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

import openai
from playwright.async_api import async_playwright, Page
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Types
class FormInput:
    def __init__(self, selector: str, tag: str, input_type: str, name: str, labels: List[str], placeholder: str):
        self.selector = selector
        self.tag = tag
        self.type = input_type
        self.name = name
        self.labels = labels
        self.placeholder = placeholder

class Profile:
    def __init__(self, first_name: str, last_name: str, email: str, phone: str, location: str, 
                 linkedin: Optional[str] = None, website: Optional[str] = None):
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.phone = phone
        self.location = location
        self.linkedin = linkedin
        self.website = website

class Mapping:
    def __init__(self, selector: str, target_field: str, confidence: float):
        self.selector = selector
        self.target_field = target_field
        self.confidence = confidence

class Response:
    def __init__(self, mappings: List[Mapping], cover_letter: Optional[str] = None, 
                 unmatched: Optional[List[str]] = None, meta: Optional[Dict] = None):
        self.mappings = mappings
        self.cover_letter = cover_letter
        self.unmatched = unmatched or []
        self.meta = meta or {}

# Phase 1: COLLECT
async def collect_form_inputs(page: Page) -> List[FormInput]:
    """Collect form inputs with smart selectors and labels, scrolling to find all fields."""
    # First, scroll through the entire page to load all dynamic content
    await page.evaluate("""() => {
        // Scroll to bottom to load lazy content
        window.scrollTo(0, document.body.scrollHeight);
        
        // Wait a bit for any dynamic content to load
        return new Promise(resolve => setTimeout(resolve, 1000));
    }""")
    
    # Scroll back to top
    await page.evaluate("window.scrollTo(0, 0)")
    
    # Now collect all form inputs
    return await page.evaluate("""() => {
        const els = Array.from(document.querySelectorAll('input, textarea, select'));
        
        return els.map(el => {
            const htmlEl = el;
            
            // Inline label extraction
            let labelText = '';
            const id = el.getAttribute('id');
            if (id) {
                const lab = document.querySelector(`label[for="${CSS.escape(id)}"]`);
                if (lab) labelText = lab.textContent?.trim() || '';
            }
            if (!labelText) {
                const lab = el.closest('label') || el.parentElement?.querySelector('label');
                labelText = lab ? lab.textContent?.trim() || '' : '';
            }

            // Inline selector generation
            let selector = '';
            if (htmlEl.id) {
                selector = `#${CSS.escape(htmlEl.id)}`;
            } else if (el.getAttribute('name')) {
                selector = `${el.tagName.toLowerCase()}[name="${el.getAttribute('name')}"]`;
            } else {
                // Fallback path
                const pathParts = [];
                let current = el;
                while (current && current !== document.body && pathParts.length < 4) {
                    const tag = current.tagName.toLowerCase();
                    const siblings = Array.from(current.parentElement?.children || [])
                        .filter(n => n.tagName.toLowerCase() === tag);
                    const idx = siblings.indexOf(current) + 1;
                    pathParts.unshift(`${tag}:nth-of-type(${idx})`);
                    current = current.parentElement;
                }
                selector = pathParts.join(' > ');
            }

            const labels = [
                labelText,
                el.getAttribute('aria-label') || '',
                htmlEl.placeholder || ''
            ].filter(Boolean);

            return {
                selector,
                tag: el.tagName.toLowerCase(),
                type: htmlEl.type || '',
                name: el.getAttribute('name') || '',
                labels,
                placeholder: htmlEl.placeholder || ''
            };
        });
    }""")

async def collect_job_text(page: Page) -> str:
    """Extract job description text from the page, scrolling to capture all content."""
    return await page.evaluate("""() => {
        // Scroll through the page to ensure all content is loaded
        const scrollHeight = document.body.scrollHeight;
        const viewportHeight = window.innerHeight;
        
        // Scroll in chunks to load lazy content
        for (let i = 0; i < scrollHeight; i += viewportHeight) {
            window.scrollTo(0, i);
        }
        
        // Scroll back to top
        window.scrollTo(0, 0);
        
        // Now collect text from all relevant sections
        const targets = document.querySelectorAll('main, article, [role=main], .posting, .description, .job-description, .requirements, .responsibilities, body');
        let best = '';
        
        targets.forEach(t => {
            const txt = t.innerText || '';
            if (txt.length > best.length) best = txt;
        });
        
        return best.slice(0, 30000); // Increased limit for more comprehensive capture
    }""")

# Phase 2: UNDERSTAND
async def plan_application(cv_text: str, profile: Profile, job_text: str, form_inputs: List[FormInput]) -> Response:
    """Send structured data to LLM for planning."""
    client = openai.AsyncOpenAI(api_key=os.getenv('OPENAI_API_KEY'))
    
    if not os.getenv('OPENAI_API_KEY'):
        raise ValueError("OPENAI_API_KEY not set")

    system_prompt = """You map job application form fields to applicant data and return strict JSON. Only map when highly confident. Prefer selectors with id/name. Include a confidence score per mapping. If a cover letter field exists, return a short tailored letter. Keep outputs under 20k chars.

Return JSON matching this exact schema:
{
  "mappings": [{"selector": "string", "targetField": "firstName|lastName|email|phone|location|linkedin|website|resumeUpload|coverLetter", "confidence": 0.0}],
  "coverLetter": {"present": true, "text": "string"},
  "unmatched": [{"selector": "string", "reason": "string"}],
  "meta": {"atsGuess": "Greenhouse|Lever|Workday|unknown", "notes": "string"}
}"""

    # Build structured payload
    payload = {
        "cv": {"rawText": cv_text},
        "profile": {
            "firstName": profile.first_name,
            "lastName": profile.last_name,
            "email": profile.email,
            "phone": profile.phone,
            "location": profile.location,
            "linkedin": profile.linkedin,
            "website": profile.website,
        },
        "job": {"pageText": job_text},
        "form": {
            "inputs": [
                {
                    "selector": inp.selector,
                    "tag": inp.tag,
                    "type": inp.type,
                    "name": inp.name,
                    "labels": inp.labels,
                    "placeholder": inp.placeholder
                }
                for inp in form_inputs
            ]
        }
    }

    response = await client.chat.completions.create(
        model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
        temperature=0.1,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(payload, indent=2)}
        ]
    )

    content = response.choices[0].message.content or "{}"
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        print("⚠️  Failed to parse LLM response, using defaults")
        data = {}

    # Parse mappings
    mappings = []
    for m in data.get('mappings', []):
        mappings.append(Mapping(
            selector=m.get('selector', ''),
            target_field=m.get('targetField', ''),
            confidence=float(m.get('confidence', 0.0))
        ))

    return Response(
        mappings=mappings,
        cover_letter=data.get('coverLetter', {}).get('text') if data.get('coverLetter', {}).get('present') else None,
        unmatched=data.get('unmatched', []),
        meta=data.get('meta', {})
    )

# Phase 3: ACT
async def apply_mappings(page: Page, response: Response, profile: Profile, cv_path: Optional[str] = None) -> Dict[str, Any]:
    """Apply the LLM mappings to fill the form."""
    report = {"filled": [], "skipped": [], "warnings": []}

    for mapping in response.mappings:
        if mapping.confidence < 0.7:
            report["skipped"].append({
                "selector": mapping.selector,
                "field": mapping.target_field,
                "reason": f"Low confidence: {mapping.confidence}"
            })
            continue

        try:
            if mapping.target_field == "resumeUpload":
                if cv_path:
                    await page.set_input_files(mapping.selector, cv_path)
                    report["filled"].append({
                        "selector": mapping.selector,
                        "field": mapping.target_field,
                        "value": cv_path
                    })
                else:
                    report["skipped"].append({
                        "selector": mapping.selector,
                        "field": mapping.target_field,
                        "reason": "No CV file path provided"
                    })

            elif mapping.target_field == "coverLetter":
                if response.cover_letter:
                    await page.fill(mapping.selector, response.cover_letter)
                    await page.locator(mapping.selector).dispatch_event('input')
                    await page.locator(mapping.selector).dispatch_event('change')
                    report["filled"].append({
                        "selector": mapping.selector,
                        "field": mapping.target_field,
                        "value": response.cover_letter[:50] + "..."
                    })
                else:
                    report["skipped"].append({
                        "selector": mapping.selector,
                        "field": mapping.target_field,
                        "reason": "No cover letter text available"
                    })

            else:
                # Map profile fields
                field_map = {
                    "firstName": profile.first_name,
                    "lastName": profile.last_name,
                    "email": profile.email,
                    "phone": profile.phone,
                    "location": profile.location,
                    "linkedin": profile.linkedin,
                    "website": profile.website,
                }
                
                value = field_map.get(mapping.target_field, "")
                if value:
                    await page.fill(mapping.selector, str(value))
                    await page.locator(mapping.selector).dispatch_event('input')
                    await page.locator(mapping.selector).dispatch_event('change')
                    report["filled"].append({
                        "selector": mapping.selector,
                        "field": mapping.target_field,
                        "value": str(value)
                    })
                else:
                    report["skipped"].append({
                        "selector": mapping.selector,
                        "field": mapping.target_field,
                        "reason": "No value in profile"
                    })

        except Exception as e:
            report["warnings"].append({
                "selector": mapping.selector,
                "message": f"Failed to fill {mapping.target_field}: {str(e)}"
            })

    return report

# Phase 4: VERIFY
async def validate_fields(page: Page, response: Response) -> List[Dict[str, str]]:
    """Validate that mapped fields are actually filled."""
    issues = []

    for mapping in response.mappings:
        if mapping.target_field == "resumeUpload":
            continue

        try:
            value = await page.input_value(mapping.selector)
            if not value and mapping.confidence >= 0.7:
                issues.append({
                    "selector": mapping.selector,
                    "issue": "High confidence mapping but field is empty"
                })
        except Exception as e:
            issues.append({
                "selector": mapping.selector,
                "issue": f"Could not validate field: {str(e)}"
            })

    return issues

async def main():
    """Main CLI entry point."""
    if len(sys.argv) < 2 or sys.argv[1] != "apply":
        print("Usage: python applyai.py apply --url <url> --cv-text <text> --first-name <name> --last-name <name> --email <email> --phone <phone> --location <location>")
        sys.exit(1)

    # Parse arguments (simple parsing for demo)
    args = sys.argv[2:]
    url = None
    cv_text = None
    first_name = None
    last_name = None
    email = None
    phone = None
    location = None
    cv_path = None
    linkedin = None
    website = None

    for i, arg in enumerate(args):
        if arg == "--url" and i + 1 < len(args):
            url = args[i + 1]
        elif arg == "--cv-text" and i + 1 < len(args):
            cv_text = args[i + 1]
        elif arg == "--first-name" and i + 1 < len(args):
            first_name = args[i + 1]
        elif arg == "--last-name" and i + 1 < len(args):
            last_name = args[i + 1]
        elif arg == "--email" and i + 1 < len(args):
            email = args[i + 1]
        elif arg == "--phone" and i + 1 < len(args):
            phone = args[i + 1]
        elif arg == "--location" and i + 1 < len(args):
            location = args[i + 1]
        elif arg == "--cv-path" and i + 1 < len(args):
            cv_path = args[i + 1]
        elif arg == "--linkedin" and i + 1 < len(args):
            linkedin = args[i + 1]
        elif arg == "--website" and i + 1 < len(args):
            website = args[i + 1]

    if not all([url, cv_text, first_name, last_name, email, phone, location]):
        print("❌ Missing required arguments")
        sys.exit(1)

    # Create output directory
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    out_dir = Path(f"runs/{timestamp}")
    out_dir.mkdir(parents=True, exist_ok=True)

    print("🎯 Phase 1: COLLECT - Opening browser and gathering data...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # Visible by default
        context = await browser.new_context()
        page = await context.new_page()

        try:
            # Navigate and collect
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_load_state("networkidle")

            form_inputs_data = await collect_form_inputs(page)
            form_inputs = [
                FormInput(
                    selector=data["selector"],
                    tag=data["tag"],
                    input_type=data["type"],
                    name=data["name"],
                    labels=data["labels"],
                    placeholder=data["placeholder"]
                )
                for data in form_inputs_data
            ]

            job_text = await collect_job_text(page)

            print(f"📝 Found {len(form_inputs)} form inputs")
            print(f"📄 Collected {len(job_text)} chars of job text")

            # Build profile
            profile = Profile(
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                location=location,
                linkedin=linkedin,
                website=website
            )

            # Save collected data
            collected_data = {
                "cv": {"rawText": cv_text},
                "profile": profile.__dict__,
                "job": {"pageText": job_text},
                "form": {"inputs": [inp.__dict__ for inp in form_inputs]}
            }
            
            with open(out_dir / "1-collected.json", "w") as f:
                json.dump(collected_data, f, indent=2)

            print("🧠 Phase 2: UNDERSTAND - Sending to LLM for planning...")

            # Get LLM plan
            response = await plan_application(cv_text, profile, job_text, form_inputs)

            print(f"💡 LLM planned {len(response.mappings)} mappings")
            print(f"🎯 ATS guess: {response.meta.get('atsGuess', 'unknown')}")

            # Save plan
            with open(out_dir / "2-plan.json", "w") as f:
                json.dump({
                    "mappings": [m.__dict__ for m in response.mappings],
                    "coverLetter": response.cover_letter,
                    "unmatched": response.unmatched,
                    "meta": response.meta
                }, f, indent=2)

            print("⚡ Phase 3: ACT - Filling form fields...")

            # Apply mappings
            fill_report = await apply_mappings(page, response, profile, cv_path)

            print(f"✅ Filled {len(fill_report['filled'])} fields")
            print(f"⏭️  Skipped {len(fill_report['skipped'])} fields")
            print(f"⚠️  {len(fill_report['warnings'])} warnings")

            # Save fill report
            with open(out_dir / "3-fill-report.json", "w") as f:
                json.dump(fill_report, f, indent=2)

            print("🔍 Phase 4: VERIFY - Validating results...")

            # Validate
            issues = await validate_fields(page, response)

            if issues:
                print(f"❌ Found {len(issues)} validation issues")
                for issue in issues:
                    print(f"   {issue['selector']}: {issue['issue']}")
            else:
                print("✅ All validations passed")

            # Save validation
            with open(out_dir / "4-validation.json", "w") as f:
                json.dump({"issues": issues}, f, indent=2)

            print("👁️  Paused for human review. Close the browser window to continue.")
            print(f"📁 All artifacts saved to: {out_dir}")

            # Wait for user to close browser
            try:
                await page.wait_for_event("close", timeout=0)  # Wait indefinitely
            except:
                pass

        finally:
            await browser.close()

    print("🎉 Application automation complete!")

if __name__ == "__main__":
    asyncio.run(main())
