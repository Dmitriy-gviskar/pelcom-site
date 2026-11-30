<?php
// Pure validation shared by the live endpoint and non-delivering local checks.
function pelcomLeadTrim(string $value): string {
    return preg_replace('/^[\s\p{Z}\x{feff}]+|[\s\p{Z}\x{feff}]+$/u','',$value) ?? trim($value);
}
function pelcomLeadValidationError(array $data): ?string {
    $name=pelcomLeadTrim((string)($data['name'] ?? ''));
    $phone=pelcomLeadTrim((string)($data['phone'] ?? ''));
    $digits=preg_replace('/\D/','',$phone);
    if($name==='' || mb_strlen($name)>150) return 'Укажите имя';
    if(!preg_match('/^\+?[0-9 ()\x{00a0}.\-]+$/uD',$phone) || strlen($digits)<7 || strlen($digits)>15 || mb_strlen($phone)>80) {
        return 'Укажите телефон: от 7 до 15 цифр, без букв';
    }
    // A general request opened on /partners/ has no company field and remains valid.
    if((($data['form'] ?? '')==='partnerOk' || array_key_exists('company',$data)) && pelcomLeadTrim((string)($data['company'] ?? ''))==='') {
        return 'Укажите компанию';
    }
    return null;
}
