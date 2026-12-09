$(function () {
    // 화면 이동 없이 선택한 주제나 입력한 질문을 Django에 전송
    $("#topic-form button").click(function (event) {
        event.preventDefault();
        sendQuestion($("#topic-form"), "&topic=" + this.value);
    });
    $("#question-form").submit(function (event) {
        event.preventDefault();
        sendQuestion($(this), "");
    });

    function sendQuestion(form, extra) {
        $("#answer").prop("hidden", false);
        $("#answer-source").prop("hidden", true);
        $("#answer-title").text("");
        $("#answer-text").text("관련 자료를 확인하는 중입니다.");
        $.ajax({
            url: form.attr("action"),
            type: "POST",
            data: form.serialize() + extra,
            success: function (data) {
                $("#answer-title").text(data.title);
                $("#answer-text").text(data.answer);
                $("#answer-source").attr("href", data.source).prop("hidden", false);
            },
            error: function (error) {
                if (error.responseJSON) {
                    $("#answer-text").text(error.responseJSON.error);
                } else {
                    $("#answer-text").text("자료를 가져오지 못했습니다.");
                }
            }
        });
    }
});
