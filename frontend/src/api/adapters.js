// Turn API responses into the shapes the existing components already render.
const money = (n, cur) => n == null ? 'Not published' : `${cur} ${n.toLocaleString('en-US')}`;
const time = t => t.slice(0, 5);
const day = d => new Date(d + 'T00:00:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });

export const toCourses = list => list.map(c => {
  const fee = k => money(c[k], c.currency);
  return {
    code: c.code, name: c.name, group: c.group_name,
    subjects: c.subjects.join(', '), duration: c.duration, monthly: fee('fee_monthly'),
    info: [
      ['Eligibility', c.eligibility],
      ['Duration', c.duration],
      ['Next intake', c.intake_dates.map(day).join(', ')],
      ['Subjects covered', c.subjects.join(', ')],
      ['Available batches', c.batches.map(b => `${b.name} (${b.days}) ${time(b.start_time)}–${time(b.end_time)}${b.status === 'scheduled' ? '' : `, ${b.status}`}`).join('; ')],
      ['Weekly timetable', Object.entries(c.weekly_timetable).map(([d, s]) => `${d}: ${s.join(', ')}`).join('; ')],
      ['Certificate', c.certificate],
    ].filter(r => r[1]),
    fees: [
      ['Monthly tuition', fee('fee_monthly')], ['Admission fee', fee('fee_admission')],
      ['Registration fee', fee('fee_registration')], ['Study materials fee', fee('fee_materials')],
      ['Examination fee', fee('fee_exam')], ['Laboratory fee', fee('fee_lab')],
      ['Security deposit (refundable)', fee('fee_deposit')], ['Due at joining', fee('due_at_joining')],
      ['Total estimated cost', fee('total_estimated_cost')],
    ],
    syllabus: Object.entries(c.syllabus),
    outcomes: c.description.split('•').map(s => s.trim()).filter(Boolean),
  };
});

// The API has many fine-grained categories; group them into the three existing filter tabs.
const faqGroup = cat => cat === 'admission' ? 'Admissions'
  : ['fees', 'course_fee', 'payments', 'discounts'].includes(cat) ? 'Fees and payments' : 'Courses and campus';
export const toFaqs = list => list.map(f => ({ q: f.question, a: f.answer, cat: faqGroup(f.category) }));

export const toInstitute = i => i;
