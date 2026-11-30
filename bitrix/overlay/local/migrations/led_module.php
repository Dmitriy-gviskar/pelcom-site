<?php
// One-off owner-authorized replacement; never runnable through HTTP.
if (PHP_SAPI !== 'cli') { http_response_code(403); exit; }
$_SERVER['DOCUMENT_ROOT']=realpath($argv[1] ?? '');
$backup=$argv[2] ?? '';
if (!$backup || !is_dir($backup) || is_file($backup.'/cms-before.json')) throw new RuntimeException('Fresh private backup directory required');
$_SERVER['HTTP_HOST']='pelcom-tech.ru';
define('NO_KEEP_STATISTIC',true);define('NOT_CHECK_PERMISSIONS',true);define('BX_NO_ACCELERATOR_RESET',true);
require $_SERVER['DOCUMENT_ROOT'].'/bitrix/modules/main/include/prolog_before.php';
if (!\Bitrix\Main\Loader::includeModule('iblock')) throw new RuntimeException('iblock missing');
$root=$_SERVER['DOCUMENT_ROOT'];$asset=$root.'/img/renders/led-module.png';
$digest='671a5f3b137f8950a0add82b539ab2effdeb3ea44be3fd22f06b59b9322de7f9';
if(hash_file('sha256',$asset)!==$digest)throw new RuntimeException('Unexpected source PNG');
$block=CIBlock::GetList([],['TYPE'=>'pelcom','CODE'=>'pelcom_led'])->Fetch();
if(!$block)throw new RuntimeException('LED block missing');
function ledState($block){
 $rows=[];$els=CIBlockElement::GetList(['ID'=>'ASC'],['IBLOCK_ID'=>$block],false,false,['ID','IBLOCK_ID','NAME','CODE','ACTIVE','PREVIEW_TEXT','DETAIL_TEXT','SORT']);
 while($ob=$els->GetNextElement()){$f=$ob->GetFields();$p=$ob->GetProperties();$values=[];foreach($p as $code=>$v)$values[$code]=$v['~VALUE']??$v['VALUE'];ksort($values);$rows[]=['fields'=>$f,'values'=>$values];}return $rows;
}
$before=ledState($block['ID']);
if(array_column(array_column($before,'fields'),'CODE')!==['led-indoor','led-outdoor'])throw new RuntimeException('Unexpected LED models');
$originals=[];$changes=[];
foreach($before as $row){
 $props=[];
 foreach(['CARD_PHOTO','DETAIL_PHOTO'] as $k){
  $id=$row['values'][$k];if(!$id)continue;$path=CFile::GetPath($id);
  if($path!='/upload/iblock/c00/1vfz3206gbo94syow4y1hwwk361cpd08.jpg')throw new RuntimeException('Photo changed since review');
  $record=CFile::GetFileArray($id);$originals[$path]=$record;
  $props[$k]=['VALUE'=>CFile::MakeFileArray($asset),'DESCRIPTION'=>''];
 }
 foreach(['CARD_IMAGE','DETAIL_IMAGE'] as $k){if($row['values'][$k]==='/img/renders/led.jpg')$props[$k]='/img/renders/led-module.png';elseif($row['values'][$k])throw new RuntimeException('Fallback changed since review');}
 $changes[$row['fields']['ID']]=$props;
}
foreach($originals as $path=>$record){if(!copy($root.$path,$backup.'/'.basename($path)))throw new RuntimeException('Cannot back up photo');}
file_put_contents($backup.'/cms-before.json',json_encode(['models'=>$before,'files'=>$originals],JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
$connection=\Bitrix\Main\Application::getConnection();$connection->startTransaction();
try{
 foreach($changes as $id=>$props)CIBlockElement::SetPropertyValuesEx($id,$block['ID'],$props);
 $after=ledState($block['ID']);
 foreach($after as $i=>$row){
  if($row['fields']!==$before[$i]['fields'])throw new RuntimeException('Non-image fields changed');
  foreach($row['values'] as $k=>$v){
   if(!array_key_exists($k,$changes[$row['fields']['ID']])){if($v!==$before[$i]['values'][$k])throw new RuntimeException('Unrelated property changed: '.$k);continue;}
   if(in_array($k,['CARD_PHOTO','DETAIL_PHOTO'])){if(!$v||hash_file('sha256',$root.CFile::GetPath($v))!==$digest)throw new RuntimeException('New photo failed verification');}
   elseif($v!=='/img/renders/led-module.png')throw new RuntimeException('New fallback failed verification');
  }
 }
 $connection->commitTransaction();
 file_put_contents($backup.'/cms-after.json',json_encode($after,JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
 echo json_encode($after,JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES);
}catch(Throwable $e){$connection->rollbackTransaction();throw $e;}
finally{
 // Bitrix may remove replaced file resources. Retain the original URL and bytes.
 foreach($originals as $path=>$record){if(!is_dir(dirname($root.$path)))mkdir(dirname($root.$path),0755,true);if(!is_file($root.$path))copy($backup.'/'.basename($path),$root.$path);if(hash_file('sha256',$root.$path)!==hash_file('sha256',$backup.'/'.basename($path)))throw new RuntimeException('Original photo preservation failed');}
}
