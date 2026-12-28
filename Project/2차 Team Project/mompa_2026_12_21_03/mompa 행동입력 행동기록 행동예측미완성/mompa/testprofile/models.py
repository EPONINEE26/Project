from django.db import models



# 테스트 회원 테이블
class TestMember(models.Model):

    # 회원 번호 (PK)
    member_id = models.BigAutoField(primary_key=True)

    # 이메일
    email = models.EmailField(unique=True)

    # 회원 이름
    name = models.CharField(max_length=50)

    # 생성시간
    created_at = models.DateTimeField(auto_now_add=True)

    # 수정시간
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.member_id}, {self.name}'
#-------------------------------------------------------------------------------------------------------
#-------------------------------------------------------------------------------------------------------
# 테스트 아이 프로필 테이블
class TestChild(models.Model):

    # 아이 번호 (PK)
    child_id = models.BigAutoField(primary_key=True)

    # 회원 번호 (FK)
    member = models.ForeignKey(
        TestMember,
        on_delete=models.CASCADE
    )

    # 아이 이름
    name = models.CharField(max_length=50)

    # 생년월일
    birth_date = models.DateField()

    # 성별
    gender = models.CharField(
        max_length=10,
        choices=[
            ('male', '남자'),
            ('female', '여자'),
        ],
        blank=True,
        default=''
    )

    # 생성시간
    created_at = models.DateTimeField(auto_now_add=True)

    # 수정시간
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.child_id}, {self.name}, {self.birth_date}, {self.gender}'