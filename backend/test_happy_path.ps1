$ErrorActionPreference = "Stop"
$BASE = "http://127.0.0.1:8000/api"
$serverJob = $null

try {
  $listener = Test-NetConnection -ComputerName "127.0.0.1" -Port 8000 -WarningAction SilentlyContinue
  if (-not $listener.TcpTestSucceeded) {
    $serverJob = Start-Job -ScriptBlock {
      Set-Location "D:\Projects\kilimanjaro stays\backend"
      & ".\venv\Scripts\python.exe" "manage.py" "runserver" "127.0.0.1:8000" --noreload
    }
    Start-Sleep -Seconds 3
  }

  $ADMIN_TOKEN = (Invoke-RestMethod -Method Post -Uri "$BASE/auth/login/" -ContentType "application/json" -Body '{"username":"admin_ks","password":"Admin@123"}').access
  $LANDLORD_TOKEN = (Invoke-RestMethod -Method Post -Uri "$BASE/auth/login/" -ContentType "application/json" -Body '{"username":"landlord_dodoma","password":"Landlord@123"}').access
  $TENANT_TOKEN = (Invoke-RestMethod -Method Post -Uri "$BASE/auth/login/" -ContentType "application/json" -Body '{"username":"tenant_kili","password":"Tenant@123"}').access

  $ADMIN_HDR = @{ Authorization = "Bearer $ADMIN_TOKEN" }
  $LL_HDR = @{ Authorization = "Bearer $LANDLORD_TOKEN" }
  $TN_HDR = @{ Authorization = "Bearer $TENANT_TOKEN" }

  $PROP_BODY = @{
    title = "2BR Apartment - Kisasa Dodoma"
    description = "Clean apartment with water backup and smart access support."
    property_type = "APARTMENT"
    city = "Dodoma"
    district = "Dodoma MJ"
    ward_or_street = "Kisasa"
    bedrooms = 2
    bathrooms = 2
    monthly_rent_tzs = 450000
    min_advance_months = 3
    security_deposit_tzs = 450000
    rental_terms = "Monthly rent due on 1st; notice period per agreement."
    ownership_doc_ref = "DOD-KIS-901"
  } | ConvertTo-Json

  $PROP = Invoke-RestMethod -Method Post -Uri "$BASE/properties/" -Headers $LL_HDR -ContentType "application/json" -Body $PROP_BODY
  $PROP_ID = $PROP.id
  Write-Host "1. Property created: $PROP_ID"

  Invoke-RestMethod -Method Post -Uri "$BASE/properties/$PROP_ID/submit-review/" -Headers $LL_HDR | Out-Null
  Invoke-RestMethod -Method Post -Uri "$BASE/properties/$PROP_ID/admin-decision/" -Headers $ADMIN_HDR -ContentType "application/json" -Body '{"decision":"APPROVE","reason":"Verified"}' | Out-Null
  Write-Host "2. Submitted & approved (PUBLISHED)"

  $APP_BODY = @{
    property = $PROP_ID
    intended_move_in = "2026-12-14"
    proposed_months = 6
    message = "Ready to proceed."
  } | ConvertTo-Json

  $APP = Invoke-RestMethod -Method Post -Uri "$BASE/tenancies/applications/" -Headers $TN_HDR -ContentType "application/json" -Body $APP_BODY
  $DECISION = Invoke-RestMethod -Method Post -Uri "$BASE/tenancies/applications/$($APP.id)/decision/" -Headers $LL_HDR -ContentType "application/json" -Body '{"decision":"APPROVE"}'
  $AGR_ID = $DECISION.agreement.id
  Write-Host "3. Application approved; Agreement: $AGR_ID"

  Invoke-RestMethod -Method Post -Uri "$BASE/tenancies/agreements/$AGR_ID/sign/" -Headers $TN_HDR | Out-Null
  $SIGNED_AGR = Invoke-RestMethod -Method Post -Uri "$BASE/tenancies/agreements/$AGR_ID/sign/" -Headers $LL_HDR
  Write-Host "4. Agreement status: $($SIGNED_AGR.status)"

  $PAY_BODY = @{ agreement = $AGR_ID; amount_tzs = 450000; due_date = "2026-12-14" } | ConvertTo-Json
  $PAY = Invoke-RestMethod -Method Post -Uri "$BASE/billing/payments/mock-initiate/" -Headers $TN_HDR -ContentType "application/json" -Body $PAY_BODY
  $CONFIRMED_PAY = Invoke-RestMethod -Method Post -Uri "$BASE/billing/payments/$($PAY.id)/confirm/" -Headers $LL_HDR
  Write-Host "5. Receipt: $($CONFIRMED_PAY.receipt.receipt_number)"

  $GRANT_BODY = @{ agreement = $AGR_ID; mock_device_id = "KS-LOCK-KISASA-01" } | ConvertTo-Json
  $GRANT = Invoke-RestMethod -Method Post -Uri "$BASE/smart-access/grants/issue-mock/" -Headers $LL_HDR -ContentType "application/json" -Body $GRANT_BODY
  $UNLOCK_BODY = @{ pin_code = $GRANT.pin_code } | ConvertTo-Json
  $UNLOCK = Invoke-RestMethod -Method Post -Uri "$BASE/smart-access/grants/$($GRANT.id)/mock-unlock/" -Headers $TN_HDR -ContentType "application/json" -Body $UNLOCK_BODY
  Write-Host "6. Unlock granted: $($UNLOCK.granted) | PIN: $($GRANT.pin_code)"

  $AUDITS = Invoke-RestMethod -Method Get -Uri "$BASE/audit-logs/" -Headers $ADMIN_HDR
  Write-Host "7. Total audit logs: $($AUDITS.Count)"
}
finally {
  if ($serverJob) {
    Stop-Job $serverJob -ErrorAction SilentlyContinue
    Remove-Job $serverJob -Force -ErrorAction SilentlyContinue
  }
}
