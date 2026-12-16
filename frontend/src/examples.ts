import type { ProfileId } from './types'

export const examples: { id: string; title: string; detail: string; profile: ProfileId; text: string }[] = [
  {
    id: 'bank', title: 'Bank complaint', detail: 'Payment and account details', profile: 'financial',
    text: 'Summarize this bank complaint and draft a short follow-up.\n\nMy name is Asha Rao. My bank account number is 413526789024 and the IFSC is FICT0000420. Aadhaar: 2345 6789 0124. PAN: ZZZPZ0123Z. I paid using asha-demo@upi. Please reply to asha@example.com. The invoice reference is INV-042. Asha Rao needs a status update.',
  },
  {
    id: 'health', title: 'Healthcare report', detail: 'Patient and medical record details', profile: 'healthcare',
    text: 'Turn this care note into a simple appointment reminder.\n\nPatient Maya Patel has a follow-up next Tuesday. Patient ID is MRN-7302. DOB: 18/04/1992. Contact maya@example.org. Remind Maya Patel to bring the previous report.',
  },
  {
    id: 'business', title: 'Business email', detail: 'Client contacts and invoice references', profile: 'business',
    text: 'Draft a payment reminder for Asha Rao regarding invoice INV-042.\n\nClient ID: CX-2048. Contact asha@example.com. Keep it polite and concise.',
  },
  {
    id: 'student', title: 'Student document', detail: 'Personal and contact information', profile: 'personal',
    text: 'Rewrite this student registration note in two sentences.\n\nStudent Arjun Mehta lives at 24 Cedar Lane. Date of birth: 2005-09-14. Email: arjun@example.net. Mobile: +91 60000 12345. Please tell Arjun Mehta when orientation begins.',
  },
]

