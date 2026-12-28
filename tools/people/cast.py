# Who lives in Miami Beach, and which motion clips they need.
CAST = {
 # id: Rocketbox avatar folder (under Assets/Avatars)
 'f01':'Adults/Female_Adult_01','f02':'Adults/Female_Adult_02','f03':'Adults/Female_Adult_03','f05':'Adults/Female_Adult_05',
 'f07':'Adults/Female_Adult_07','f08':'Adults/Female_Adult_08','f09':'Adults/Female_Adult_09',
 'f12':'Adults/Female_Adult_12','f13':'Adults/Female_Adult_13','f14':'Adults/Female_Adult_14','f17':'Adults/Female_Adult_17',
 'fb1':'Professions/Business_Female_01','fb2':'Professions/Business_Female_02','fs2':'Professions/Sports_Female_02','fc1':'Professions/Chef_Female_01',
 'm01':'Adults/Male_Adult_01','m02':'Adults/Male_Adult_02','m03':'Adults/Male_Adult_03','m04':'Adults/Male_Adult_04',
 'm06':'Adults/Male_Adult_06','m07':'Adults/Male_Adult_07','m09':'Adults/Male_Adult_09','m12':'Adults/Male_Adult_12',
 'm13':'Adults/Male_Adult_13','m15':'Adults/Male_Adult_15','m17':'Adults/Male_Adult_17','m18':'Adults/Male_Adult_18',
 'mb2':'Professions/Business_Male_02','mb5':'Professions/Business_Male_05','mb6':'Professions/Business_Male_06','mc7':'Professions/Construction_Male_07',
 'md1':'Professions/Delivery_Male_01','ms4':'Professions/Sports_Male_04',
 'm11':'Adults/Male_Adult_11','mp6':'Professions/Police_Male_06','mp2':'Professions/Police_Male_02',
}
S='all_animations_max_motextr_static/'; XY='all_animations_max_motextr_xy/'; XYZ='all_animations_max_motextr_xyz/'
# name: (source, fps, max seconds, loop)
def clips(g):
    f = g=='f'
    c = {
     'walk1':(XY+'walk_neutral_01',30,0,1),'walk2':(XY+'walk_neutral_02',30,0,1),'walk3':(XY+('walk_self-assured' if f else 'walk_cool_01'),30,0,1),
     'walk4':(XY+'walk_neutral_03',30,0,1),'stroll':(XY+'walk_stroll_01',30,0,1),'slow':(XY+'walk_slow_01',30,0,1),'fast':(XY+'walk_fast_01',30,0,1),
     'jog':(XY+'run_slow_01',30,0,1),'run':(XY+'run_neutral_01',30,0,1),'sprint':(XY+'run_fast_01',30,0,1),
     'idle1':(S+'idle_neutral_01',15,12,1),'idle2':(S+'idle_neutral_02',15,12,1),'idle3':(S+'idle_neutral_03',15,12,1),'breathe':(S+'idle_breathe_01',15,0,1),
     'wait1':(S+'idle_waiting_01',15,14,1),'look':(S+'idle_look_around_01',15,0,0),'look2':(S+'idle_look_around_03',15,0,0),
     'hair':(S+'idle_touch_hair_01',15,0,0),'stretch':(S+'idle_stretch_arms_01',15,0,0),'yawn':(S+'idle_yawn_01',15,0,0),
     'talk1':(S+'gestic_talk_neutral_01',15,12,1),'talk2':(S+'gestic_talk_neutral_02',15,12,1),'talk3':(S+'gestic_talk_relaxed_01',15,12,1),'talk4':(S+'gestic_talk_excited_01',15,12,1),
     'listen1':(S+'gestic_listen_neutral_01',15,12,1),'listen2':(S+'gestic_listen_relaxed_01',15,12,1),'nod':(S+'gestic_listen_accept_01',15,0,0),
     'laugh':(S+'gestic_laugh_low',15,0,0),'laugh2':(S+'gestic_laugh_loud',15,0,0),'shrug':(S+'gestic_shrug_01',15,0,0),'think':(S+'gestic_thoughtful_01',15,0,0),
     'point':(S+'gestic_presentation_right_01',15,0,0),
     'phone':((XYZ if f else S)+'cell_phone_talk_01',15,14,1),'text':(S+'cell_phone_textmessage',15,12,1),
     'cup':(S+'drink_idle',15,10,1),'sip':(S+'drink_drinking',15,0,0),
     'sit1':(S+'sit_chair_idle_neutral_01',15,12,1),'sit2':(S+'sit_chair_idle_relaxed_01',15,12,1),'sit3':(S+'sit_chair_idle_waiting_01',15,12,1),
     'sitlook':(S+'sit_chair_idle_look_around',15,0,0),'table1':(S+'sit_table_idle_neutral_01',15,12,1),'table2':(S+'sit_table_idle_relaxed_01',15,12,1),
     'sitdown':(XYZ+'sit_down_chair_01',30,0,0),'standup':(XYZ+'sit_stand_up_chair_01',30,0,0),
     'umbrella':(S+'umbrella_idle_01',15,8,1),'tunes':(S+'headphones_idle',15,10,1),'photo':(S+'take_picture',15,0,0),
     'wave':(S+'wave_01',15,0,0),'wave2':(S+'wave_02',15,0,0),'clap':(S+'claphands_01',15,6,1),'cheer':(S+'cheer_01',15,0,0),
     'dance1':(S+'dancing_cool',20,14,1),'dance2':(S+'dancing_neutral',20,14,1),'dance3':(S+'dancing_silly',20,14,1),
     'work':(S+'work_mid',15,10,1),'desk':(S+'work_table',15,10,1),'knock':(S+'knock_door',15,0,0),
     'turnL':(XYZ+'turn_left_90',30,0,0),'turnR':(XYZ+'turn_right_90',30,0,0),
     'crouch':(S+'crouch_idle',15,6,1),
    }
    if f: c['dance4']=(S+'dancing_affective',20,14,1)
    return {k:(v[0].split('/')[0]+'/'+g+'_'+v[0].split('/')[1],)+v[1:] for k,v in c.items()}
