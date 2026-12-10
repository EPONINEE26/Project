

function renderFamilyMembers() {
  const holder = $('#family-members');
  const members = initialData.family || [];
  if (!holder || !members.length) return;
  holder.innerHTML = '<span class="member-chip">엄마 <b>나</b></span>' + members.map(member => `<span class="member-chip">${member.relation} <b>${member.name}</b></span>`).join('');
  $('#family-summary-text').textContent = `${members.length + 1}명이 함께 기록하는 가족 공간이에요.`;
}
renderFamilyMembers();
