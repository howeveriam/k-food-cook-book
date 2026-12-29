# 재료 일러스트 공유 라이브러리

재료 이미지는 요리가 아니라 재료 단위로 관리한다. (2026-10-01 사용자 지시)
한 번 만든 재료 그림은 등록해 두고, 다른 레시피에서 같은 재료가 나오면 새로 그리지 않고 재사용한다.

## 규칙

1. 새 레시피의 재료 이미지가 필요하면, 먼저 아래 등록표에서 slug로 찾는다.
2. 이미 있는 재료는 등록된 파일을 그대로 재사용한다. 다시 생성하지 않는다.
3. 없는 재료만 Codex로 생성하고, 등록표에 한 줄 추가한다 (slug = 파일명).
4. slug는 재료의 정체성 기준이다 (예: `garlic`). 손질 상태가 달라 그림이 달라져야 하면 별도 slug를 만든다 (예: `green-onion-roots` vs 대파 전체).
5. 생성 규칙은 기존과 동일: 수채화 스타일, 흰 배경, 정사각형, 굵고 단순하게 — 작은 원형 썸네일(약 40px)에서도 읽혀야 한다.
6. 정식 라이브러리는 이 폴더의 `codex/` 하위 폴더. 이 폴더 루트에 있는 구 Muse 생성본(`media-generation-*.png`)은 폐기된 것이므로 사용하지 않는다.
7. `codex/water-pitcher-test.png`는 테스트본 — 사용 금지.

## 등록표

경로: `assets/illust/ingredients/codex/<slug>.png`

| slug | EN | KR | 최초 사용 |
|---|---|---|---|
| pork-belly | Pork belly | 삼겹살 | guun-bossam |
| water | Water | 물 | guun-bossam, tteokguk |
| yellow-onion | Sweet onion | 양파 | guun-bossam, tteokguk |
| green-onion-roots | Green onion roots | 대파뿌리 | guun-bossam |
| garlic | Garlic | 마늘 | guun-bossam |
| ginger | Ginger | 생강 | guun-bossam |
| bay-leaves | Bay leaves | 월계수잎 | guun-bossam |
| sugar | Sugar | 설탕 | guun-bossam |
| doenjang | Doenjang (Korean soybean paste) | 된장 | guun-bossam |
| soy-sauce | Soy sauce | 간장 | guun-bossam |
| corn-syrup | Corn syrup (mulyeot) | 물엿 | guun-bossam |
| la-galbi | LA galbi (flanken-cut beef short ribs) | LA 갈비 | yangnyeom-galbi |
| green-onion-chopped | Chopped green onion | 다진 대파 | yangnyeom-galbi |
| garlic-minced | Minced garlic | 간마늘 | yangnyeom-galbi, tteokguk |
| cooking-wine | Cooking wine (mat-sul) | 맛술 | yangnyeom-galbi, tteokguk |
| ginger-minced | Grated ginger | 간생강 | yangnyeom-galbi |
| black-pepper | Black pepper | 후추 | yangnyeom-galbi |
| sesame-oil | Sesame oil | 참기름 | yangnyeom-galbi, tteokguk |
| pear-juice | Pear juice | 배주스 | yangnyeom-galbi |
---
| baby-octopus | Baby octopus (jjukkumi) | 쭈꾸미 | jjukkumi-samgyeopsal |
| pork-belly-thin | Thin-sliced pork belly (daepae) | 대패삼겹살 | jjukkumi-samgyeopsal |
| cheongyang-chili | Cheongyang chili pepper | 청양고추 | jjukkumi-samgyeopsal |
| perilla-leaves | Perilla leaves (kkaennip) | 깻잎 | jjukkumi-samgyeopsal |
| oyster-sauce | Oyster sauce | 굴소스 | jjukkumi-samgyeopsal |
| chili-flakes | Chili flakes (gochugaru) | 고추가루 | jjukkumi-samgyeopsal |
| gochujang | Gochujang (red chili paste) | 고추장 | jjukkumi-samgyeopsal, tuna-sundubu |
---
| beef-short-ribs-braise | Beef short ribs (braising cut) | 찜용 소갈비 | sogalbi-jjim |
| pine-mushroom | Pine mushrooms (songi) | 송이버섯 | sogalbi-jjim |
| shiitake-v3 | Shiitake mushrooms (loose watercolor, white crackle caps) | 표고버섯 | sogalbi-jjim |
| korean-radish | Korean radish (mu) | 무 | sogalbi-jjim |
| carrot | Carrot | 당근 | sogalbi-jjim |
| green-onion-white | Green onion (white parts) | 대파 몸통 | sogalbi-jjim |
| kkwari-pepper | Kkwari peppers | 꽈리고추 | sogalbi-jjim |
| red-chili | Red chili peppers | 홍고추 | sogalbi-jjim |
| brown-sugar | Brown sugar (hwang-seoltang) | 황설탕 | sogalbi-jjim |
| instant-ramen | Instant ramen | 라면 | rabokki |
| rice-cake-wheat | Wheat rice cakes (tteokbokki tteok) | 밀떡 | rabokki |
| fish-cake-sheet | Fish cake sheets | 사각 어묵 | rabokki |
| green-onion | Green onion | 대파 | rabokki, tteokguk |
| canned-tuna | Canned tuna | 참치캔 | tuna-sundubu |
| tuna-fish-sauce | Tuna fish sauce (chamchi-aekjeot) | 참치액젓 | tuna-sundubu |
| soft-tofu | Soft tofu (sundubu) | 순두부 | tuna-sundubu |
| zucchini | Korean zucchini (aehobak) | 애호박 | tuna-sundubu |
| cooking-oil | Cooking oil | 식용유 | tuna-sundubu |
| egg | Egg | 달걀 | tuna-sundubu, tteokguk |
| rice-cake-oval | Sliced rice cakes for tteokguk | 떡국떡 | tteokguk |
| beef-brisket | Beef brisket (yangji) | 소고기 양지 | tteokguk |
| soup-soy-sauce | Soup soy sauce (guk-ganjang) | 국간장 | tteokguk |
| dried-kelp | Dried kelp (dasima) | 다시마 | tteokguk |
| dried-anchovies | Large dried anchovies for broth | 국물용 멸치 | tteokguk |
| dried-shrimp | Dried shrimp | 건새우 | tteokguk |
| salt | Salt | 소금 | tteokguk |
| sesame-seeds | Toasted sesame seeds | 통깨 | tteokguk |
| gim | Roasted seaweed (gim) | 김 | tteokguk |
