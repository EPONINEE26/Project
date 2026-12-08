// 기록 삭제 전 확인
$(function () {
    $(".record-delete").on("submit", function () {
        return confirm("이 기록을 삭제할까요?");
    });
});
