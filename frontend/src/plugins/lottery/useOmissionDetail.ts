import { ref } from 'vue';

import { fetchNumberOmissionDetail, type LotteryNumberOmissionDetail } from './api';

export function useOmissionDetail() {
  const omissionDetail = ref<LotteryNumberOmissionDetail | null>(null);
  const detailStatus = ref('');
  let request = 0;

  function clearDetail() {
    request++;
    omissionDetail.value = null;
    detailStatus.value = '';
  }

  async function loadDetail(area: 'front' | 'back', number: number) {
    clearDetail();
    const current = request;
    detailStatus.value = '正在读取号码详情…';
    try {
      const result = await fetchNumberOmissionDetail(area, number);
      if (current !== request) return;
      omissionDetail.value = result;
      detailStatus.value = '';
    } catch {
      if (current === request) detailStatus.value = '号码详情读取失败，请重新选择号码。';
    }
  }
  return { omissionDetail, detailStatus, clearDetail, loadDetail };
}
